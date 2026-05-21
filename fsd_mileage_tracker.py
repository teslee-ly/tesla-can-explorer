#!/usr/bin/env python3
"""
FSD/Autopilot 里程统计工具

支持从 CAN 总线实时获取车速和 FSD/Autopilot 状态，计算 FSD 使用里程。

支持的信号:
- MCU2/MCU3: 
  - DAS_autopilotState (值=6 表示 ACTIVE_FSD)
  - APP_sw213_autopilotIntState (值=8 表示 AUTOSTEER_ACTIVE, 值=15 表示 PARKED_FSD_AVAILABLE)
  - DI_vehicleSpeed 或 DI_uiSpeed (车速信号)

使用方法:
1. 实时模式：连接真实 CAN 设备
   python fsd_mileage_tracker.py --can-interface can0

2. 模拟测试模式：
   python fsd_mileage_tracker.py --demo

依赖:
pip install python-can cantools
"""

import time
import json
import argparse
from datetime import datetime
from typing import Optional, Dict, List, Tuple


class CANFrameLog:
    """CAN 帧日志记录器 - 记录原始帧信息"""
    
    def __init__(self, max_entries: int = 1000):
        self.max_entries = max_entries
        self.entries: List[Dict] = []
    
    def add_frame(self, frame_id: int, data: bytes, timestamp: float,
                  signal_name: str, signal_value: float, start_bit: int, 
                  bit_length: int, factor: float = 1.0, offset: float = 0.0):
        """添加一帧 CAN 数据记录"""
        entry = {
            'timestamp': timestamp,
            'frame_id_hex': f"0x{frame_id:03X}",
            'frame_id_dec': frame_id,
            'data_hex': data.hex().upper(),
            'signal_name': signal_name,
            'signal_value_raw': signal_value,
            'signal_value_scaled': signal_value * factor + offset,
            'start_bit': start_bit,
            'bit_length': bit_length,
            'factor': factor,
            'offset': offset
        }
        
        self.entries.append(entry)
        
        # 限制最大条目数
        if len(self.entries) > self.max_entries:
            self.entries.pop(0)
    
    def get_recent_frames(self, count: int = 10) -> List[Dict]:
        """获取最近的帧记录"""
        return self.entries[-count:]
    
    def export_to_json(self, filename: str):
        """导出所有帧记录到 JSON 文件"""
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(self.entries, f, indent=2, ensure_ascii=False)
        print(f"帧记录已导出到：{filename}")
    
    def format_frame_display(self, entry: Dict) -> str:
        """格式化单帧显示"""
        return (f"[{entry['frame_id_hex']}] {entry['signal_name']:30s} = "
                f"{entry['signal_value_scaled']:8.2f} (raw={entry['signal_value_raw']}, "
                f"bits={entry['start_bit']}:{entry['bit_length']}, "
                f"factor={entry['factor']}, offset={entry['offset']})")


class FSDMileageTracker:
    """FSD 里程追踪器"""
    
    # FSD 激活状态定义
    FSD_ACTIVE_STATES = {
        'DAS_autopilotState': [6],  # ACTIVE_FSD
        'APP_sw213_autopilotIntState': [15],  # PARKED_FSD_AVAILABLE
    }
    
    # Autosteer 激活状态 (包含 FSD)
    AUTOSTEER_ACTIVE_STATES = {
        'DAS_autopilotState': [3, 4, 5, 6],  # ACTIVE_NOMINAL, ACTIVE_RESTRICTED, ACTIVE_NAV, ACTIVE_FSD
        'APP_sw213_autopilotIntState': [8, 15],  # AUTOSTEER_ACTIVE, PARKED_FSD_AVAILABLE
    }
    
    def __init__(self):
        self.total_distance = 0.0  # 总里程 (km)
        self.fsd_distance = 0.0    # FSD 使用里程 (km)
        self.autopilot_distance = 0.0  # Autopilot 使用里程 (km)
        
        self.last_timestamp = None
        self.last_speed = 0.0  # km/h
        self.current_fsd_state = False
        self.current_ap_state = False
        
        # 统计数据
        self.stats = {
            'start_time': None,
            'end_time': None,
            'total_duration_seconds': 0,
            'fsd_duration_seconds': 0,
            'ap_duration_seconds': 0,
            'samples_processed': 0,
        }
        
        # CAN 帧日志
        self.frame_logger = CANFrameLog(max_entries=500)
        self.received_frames: Dict[int, Dict] = {}  # 按帧 ID 缓存最新帧
    
    def update(self, speed_kmh: float, fsd_active: bool, ap_active: bool, 
               timestamp: Optional[float] = None,
               frame_info: Optional[Dict] = None):
        """
        更新里程统计
        
        Args:
            speed_kmh: 当前车速 (km/h)
            fsd_active: FSD 是否激活
            ap_active: Autopilot 是否激活
            timestamp: 时间戳 (秒)，默认使用当前时间
            frame_info: 可选的帧信息字典，用于记录原始 CAN 帧
        """
        if timestamp is None:
            timestamp = time.time()
        
        # 计算时间间隔
        delta_seconds = 0.0
        if self.last_timestamp is not None:
            delta_seconds = timestamp - self.last_timestamp
            delta_hours = delta_seconds / 3600.0
            
            if delta_seconds > 0 and delta_seconds < 3600:  # 合理的时间间隔 (<1 小时)
                # 计算行驶距离 (km)
                # 公式：距离 = 速度 × 时间
                # 速度单位：km/h, 时间单位：h, 结果单位：km
                distance = speed_kmh * delta_hours
                
                self.total_distance += distance
                self.stats['total_duration_seconds'] += delta_seconds
                
                if fsd_active:
                    self.fsd_distance += distance
                    self.stats['fsd_duration_seconds'] += delta_seconds
                
                if ap_active:
                    self.autopilot_distance += distance
                    self.stats['ap_duration_seconds'] += delta_seconds
                
                self.stats['samples_processed'] += 1
        
        # 更新状态
        self.last_timestamp = timestamp
        self.last_speed = speed_kmh
        self.current_fsd_state = fsd_active
        self.current_ap_state = ap_active
        
        if self.stats['start_time'] is None:
            self.stats['start_time'] = datetime.fromtimestamp(timestamp)
        self.stats['end_time'] = datetime.fromtimestamp(timestamp)
        
        # 记录帧信息（如果有）
        if frame_info:
            self.received_frames[frame_info.get('frame_id', 0)] = {
                **frame_info,
                'last_update': timestamp,
                'delta_seconds': delta_seconds
            }
    
    def get_report(self) -> str:
        """生成统计报告"""
        report = []
        report.append("=" * 60)
        report.append("FSD/Autopilot 里程统计报告")
        report.append("=" * 60)
        
        if self.stats['start_time']:
            report.append(f"\n统计时间：{self.stats['start_time'].strftime('%Y-%m-%d %H:%M:%S')} - "
                         f"{self.stats['end_time'].strftime('%Y-%m-%d %H:%M:%S') if self.stats['end_time'] else '进行中'}")
        
        report.append(f"\n样本数量：{self.stats['samples_processed']}")
        report.append(f"时间间隔计算：基于 CAN 帧时间戳差值 (Δt = t_current - t_last)")
        report.append(f"里程计算公式：距离 (km) = 速度 (km/h) × 时间间隔 (h)")
        
        report.append("\n--- 里程统计 ---")
        report.append(f"总行驶里程：     {self.total_distance:8.3f} km")
        report.append(f"FSD 使用里程：    {self.fsd_distance:8.3f} km ({self._calc_pct(self.fsd_distance, self.total_distance)}%)")
        report.append(f"Autopilot 里程：  {self.autopilot_distance:8.3f} km ({self._calc_pct(self.autopilot_distance, self.total_distance)}%)")
        
        report.append("\n--- 时间统计 ---")
        total_h = self.stats['total_duration_seconds'] / 3600
        fsd_h = self.stats['fsd_duration_seconds'] / 3600
        ap_h = self.stats['ap_duration_seconds'] / 3600
        
        report.append(f"总行驶时间：     {total_h:8.3f} 小时 ({self._format_duration(self.stats['total_duration_seconds'])})")
        report.append(f"FSD 使用时间：    {fsd_h:8.3f} 小时 ({self._calc_pct(fsd_h, total_h)}%, {self._format_duration(self.stats['fsd_duration_seconds'])})")
        report.append(f"Autopilot 时间：  {ap_h:8.3f} 小时 ({self._calc_pct(ap_h, total_h)}%, {self._format_duration(self.stats['ap_duration_seconds'])})")
        
        report.append("\n--- 平均速度 ---")
        if total_h > 0:
            report.append(f"全程平均速度：   {self.total_distance / total_h:8.2f} km/h")
        if fsd_h > 0:
            report.append(f"FSD 平均速度：    {self.fsd_distance / fsd_h:8.2f} km/h")
        if ap_h > 0:
            report.append(f"Autopilot 平均速度：{self.autopilot_distance / ap_h:8.2f} km/h")
        
        # 显示最近接收的 CAN 帧信息
        if self.received_frames:
            report.append("\n--- 最近 CAN 帧信息 ---")
            for frame_id, frame_info in sorted(self.received_frames.items()):
                report.append(f"\n帧 ID: 0x{frame_id:03X} ({frame_id})")
                report.append(f"  信号名称：{frame_info.get('signal_name', 'N/A')}")
                report.append(f"  信号值：  {frame_info.get('signal_value_scaled', 'N/A')}")
                report.append(f"  起始位：  {frame_info.get('start_bit', 'N/A')}")
                report.append(f"  位长度：  {frame_info.get('bit_length', 'N/A')}")
                report.append(f"  Factor:   {frame_info.get('factor', 'N/A')}")
                report.append(f"  Offset:   {frame_info.get('offset', 'N/A')}")
                report.append(f"  原始数据：{frame_info.get('data_hex', 'N/A')}")
                if frame_info.get('delta_seconds', 0) > 0:
                    report.append(f"  时间间隔：{frame_info['delta_seconds']:.3f} 秒")
        
        report.append("=" * 60)
        return "\n".join(report)
    
    def _calc_pct(self, part: float, total: float) -> str:
        if total <= 0:
            return "0.0"
        return f"{(part / total) * 100:.1f}"
    
    def _format_duration(self, seconds: float) -> str:
        h = int(seconds // 3600)
        m = int((seconds % 3600) // 60)
        s = int(seconds % 60)
        return f"{h:02d}:{m:02d}:{s:02d}"


def parse_can_frame_for_fsd(frame_id: int, frame_data: bytes, 
                            fsd_tracker: FSDMileageTracker,
                            timestamp: float) -> tuple:
    """
    解析 CAN 帧提取 FSD 状态和车速，并记录帧信息
    
    Returns:
        (speed_kmh, fsd_active, ap_active, frame_info)
    
    信号定义（基于 Tesla Model 3/Y MCU2/MCU3）:
    - DAS_status (0x2B5): DAS_autopilotState [bit 0-3, factor=1, offset=0]
      - 6 = ACTIVE_FSD
      - 3,4,5 = 其他 Autopilot 激活状态
    - DI_speed (0x118): DI_vehicleSpeed [bit 0-15, factor=0.01, offset=0]
    """
    speed_kmh = 0.0
    fsd_active = False
    ap_active = False
    frame_info = None
    
    # 定义已知帧 ID 和信号配置
    # 注意：实际项目需要使用 DBC 文件确认这些值
    SIGNAL_CONFIG = {
        0x2B5: {  # DAS_status
            'name': 'DAS_autopilotState',
            'start_bit': 0,
            'bit_length': 4,
            'factor': 1.0,
            'offset': 0.0,
            'fsd_values': [6],
            'ap_values': [3, 4, 5, 6]
        },
        0x118: {  # DI_speed
            'name': 'DI_vehicleSpeed',
            'start_bit': 0,
            'bit_length': 16,
            'factor': 0.01,
            'offset': 0.0
        }
    }
    
    if frame_id in SIGNAL_CONFIG:
        config = SIGNAL_CONFIG[frame_id]
        
        # 根据位配置提取原始值
        start_byte = config['start_bit'] // 8
        start_bit_in_byte = config['start_bit'] % 8
        
        if config['bit_length'] == 4:
            # 4 位信号 (nibble)
            raw_value = (frame_data[start_byte] >> start_bit_in_byte) & 0x0F
        elif config['bit_length'] == 8:
            # 8 位信号 (byte)
            raw_value = frame_data[start_byte]
        elif config['bit_length'] == 16:
            # 16 位信号 (2 bytes)
            raw_value = int.from_bytes(frame_data[start_byte:start_byte+2], 
                                      byteorder='little')
        else:
            # 通用位提取
            raw_value = 0
            for i in range(config['bit_length']):
                byte_idx = (config['start_bit'] + i) // 8
                bit_idx = (config['start_bit'] + i) % 8
                if byte_idx < len(frame_data):
                    bit_value = (frame_data[byte_idx] >> bit_idx) & 1
                    raw_value |= (bit_value << i)
        
        # 计算缩放后的值
        scaled_value = raw_value * config['factor'] + config['offset']
        
        # 记录帧信息
        frame_info = {
            'frame_id': frame_id,
            'data_hex': frame_data.hex().upper(),
            'signal_name': config['name'],
            'signal_value_raw': raw_value,
            'signal_value_scaled': scaled_value,
            'start_bit': config['start_bit'],
            'bit_length': config['bit_length'],
            'factor': config['factor'],
            'offset': config['offset']
        }
        
        # 记录到日志
        fsd_tracker.frame_logger.add_frame(
            frame_id=frame_id,
            data=frame_data,
            timestamp=timestamp,
            signal_name=config['name'],
            signal_value=raw_value,
            start_bit=config['start_bit'],
            bit_length=config['bit_length'],
            factor=config['factor'],
            offset=config['offset']
        )
        
        # 处理特定信号
        if frame_id == 0x2B5:  # DAS_status - FSD 状态
            ap_state = int(scaled_value)
            if ap_state in config.get('fsd_values', []):
                fsd_active = True
                ap_active = True
            elif ap_state in config.get('ap_values', []):
                ap_active = True
        
        elif frame_id == 0x118:  # DI_speed - 车速
            speed_kmh = scaled_value
    
    return speed_kmh, fsd_active, ap_active, frame_info


def run_demo():
    """运行演示模式 - 模拟 CAN 数据"""
    print("启动 FSD 里程统计演示模式...")
    print("模拟车辆行驶数据...\n")
    
    tracker = FSDMileageTracker()
    
    # 模拟场景：车辆以不同速度和 FSD 状态行驶
    scenarios = [
        # (speed_kmh, fsd_active, ap_active, duration_seconds)
        (0, False, False, 5),      # 停车
        (30, True, True, 60),      # FSD 城市道路
        (50, True, True, 120),     # FSD 郊区
        (80, True, True, 180),     # FSD 高速
        (90, False, True, 60),     # 仅 Autopilot (ACC+车道居中)
        (60, False, False, 30),    # 人工驾驶
        (70, True, True, 90),      # FSD 再次激活
        (40, False, False, 20),    # 人工驾驶
        (0, False, False, 5),      # 停车结束
    ]
    
    current_time = time.time()
    
    for speed, fsd, ap, duration in scenarios:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] "
              f"速度={speed:3.0f} km/h, FSD={'ON' if fsd else 'OFF'}, "
              f"AP={'ON' if ap else 'OFF'}, 持续={duration}s")
        
        # 模拟每秒更新一次，并生成模拟帧信息
        for _ in range(duration):
            # 创建模拟的 CAN 帧数据
            frame_info = None
            
            # 模拟 DAS_status 帧 (0x2B5)
            if fsd or ap:
                ap_state_value = 6 if fsd else 3
                sim_data = bytes([ap_state_value, 0, 0, 0, 0, 0, 0, 0])
                _, _, _, frame_info = parse_can_frame_for_fsd(
                    0x2B5, sim_data, tracker, current_time
                )
            
            # 模拟 DI_speed 帧 (0x118)
            raw_speed = int(speed / 0.01)
            sim_speed_data = raw_speed.to_bytes(2, byteorder='little') + bytes(6)
            _, _, _, speed_frame_info = parse_can_frame_for_fsd(
                0x118, sim_speed_data, tracker, current_time
            )
            
            # 使用最新帧信息更新
            update_frame_info = speed_frame_info if speed_frame_info else frame_info
            tracker.update(speed, fsd, ap, current_time, frame_info=update_frame_info)
            current_time += 1.0
        
        time.sleep(0.1)  # 加速演示
    
    print("\n" + tracker.get_report())
    
    # 保存报告到文件
    with open('fsd_mileage_report.txt', 'w', encoding='utf-8') as f:
        f.write(tracker.get_report())
    print("\n报告已保存到：fsd_mileage_report.txt")
    
    # 导出帧记录到 JSON
    tracker.frame_logger.export_to_json('can_frames_log.json')


def run_realtime(can_interface: str):
    """运行实时模式 - 从 CAN 接口读取数据"""
    try:
        import can
    except ImportError:
        print("错误：需要安装 python-can 库")
        print("运行：pip install python-can")
        return
    
    print(f"连接到 CAN 接口：{can_interface}")
    print("按 Ctrl+C 停止统计...\n")
    
    tracker = FSDMileageTracker()
    
    try:
        bus = can.interface.Bus(interface=can_interface, bustype='socketcan')
        
        last_print_time = time.time()
        
        for msg in bus:
            speed, fsd, ap, frame_info = parse_can_frame_for_fsd(
                msg.arbitration_id, msg.data, tracker, msg.timestamp
            )
            
            # 只有当有有效数据时才更新
            if speed > 0 or fsd or ap:
                tracker.update(speed, fsd, ap, msg.timestamp, frame_info=frame_info)
            
            # 每 10 秒打印一次进度
            now = time.time()
            if now - last_print_time >= 10:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] "
                      f"FSD 里程：{tracker.fsd_distance:.3f} km | "
                      f"AP 里程：{tracker.autopilot_distance:.3f} km | "
                      f"总里程：{tracker.total_distance:.3f} km")
                last_print_time = now
    
    except KeyboardInterrupt:
        print("\n\n停止统计...")
    except Exception as e:
        print(f"错误：{e}")
        print("请确保:")
        print("  1. CAN 接口存在且已配置")
        print("  2. 有足够的权限访问 CAN 设备")
        print("  3. 已安装正确的 DBC 文件")
    finally:
        print("\n" + tracker.get_report())
        
        # 保存报告
        with open('fsd_mileage_report.txt', 'w', encoding='utf-8') as f:
            f.write(tracker.get_report())
        print("\n报告已保存到：fsd_mileage_report.txt")
        
        # 导出帧记录到 JSON
        tracker.frame_logger.export_to_json('can_frames_log.json')


def main():
    parser = argparse.ArgumentParser(
        description='FSD/Autopilot 里程统计工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    
    parser.add_argument('--demo', action='store_true',
                       help='运行演示模式（模拟数据）')
    parser.add_argument('--can-interface', type=str, default='can0',
                       help='CAN 接口名称 (默认：can0)')
    parser.add_argument('--dbc-file', type=str,
                       help='DBC 文件路径（用于解析 CAN 信号）')
    
    args = parser.parse_args()
    
    if args.demo:
        run_demo()
    else:
        run_realtime(args.can_interface)


if __name__ == '__main__':
    main()
