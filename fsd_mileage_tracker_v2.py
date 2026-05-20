#!/usr/bin/env python3
"""
FSD Mileage Tracker with Auto Gear Shift
=========================================
功能:
1. 统计 FSD 使用里程（只保留总量和最近 5 次行程）
2. 记录 CAN 帧详细信息（ID、位、值）
3. 自动换挡控制（P/R/N/D 切换）
4. 基于时间戳差值计算里程

作者：Tesla CAN Analysis Team
版本：2.0
"""

import json
import time
import argparse
import os
import sys
from datetime import datetime
from dataclasses import dataclass, asdict
from typing import Optional, List, Dict, Any
from collections import deque

# ============================================================================
# CAN 信号定义 (从 Tesla Model 3/Y MCU2/MCU3 数据提取)
# ============================================================================

@dataclass
class SignalDefinition:
    """信号定义"""
    name: str
    frame_name: str
    frame_id_hex: str
    frame_id_dec: int
    start_bit: int = 0
    bit_length: int = 8
    factor: float = 1.0
    offset: float = 0.0
    unit: str = ""


# 关键信号定义表
SIGNAL_DEFINITIONS = {
    # 车速信号
    "vehicle_speed": SignalDefinition(
        name="DI_vehicleSpeed",
        frame_name="DI_speed",
        frame_id_hex="0x257",
        frame_id_dec=599,
        start_bit=0,
        bit_length=16,
        factor=0.01,  # km/h
        offset=0.0,
        unit="km/h"
    ),
    
    # FSD 状态信号
    "fsd_state": SignalDefinition(
        name="DAS_autopilotState",
        frame_name="DAS_status",
        frame_id_hex="0x399",
        frame_id_dec=921,
        start_bit=0,
        bit_length=4,
        factor=1.0,
        offset=0.0,
        unit=""
    ),
    
    # 当前档位信号
    "current_gear": SignalDefinition(
        name="DIR_gear",
        frame_name="DIR_torque",
        frame_id_hex="0x108",
        frame_id_dec=264,
        start_bit=0,
        bit_length=4,
        factor=1.0,
        offset=0.0,
        unit=""
    ),
    
    # 刹车踏板状态
    "brake_pedal": SignalDefinition(
        name="APP_sw050_driverPressedBrakePed",
        frame_name="APP_alertLog",
        frame_id_hex="0x5E9",
        frame_id_dec=1513,
        start_bit=0,
        bit_length=1,
        factor=1.0,
        offset=0.0,
        unit=""
    ),
    
    # 方向盘角度
    "steering_angle": SignalDefinition(
        name="APP_sw011_scaSteerAngle",
        frame_name="APP_alertLog",
        frame_id_hex="0x5E9",
        frame_id_dec=1513,
        start_bit=0,
        bit_length=16,
        factor=0.1,  # degrees
        offset=0.0,
        unit="deg"
    ),
    
    # 自动换挡请求
    "autoshift_direction": SignalDefinition(
        name="DAS_autoshiftUpcomingDirection",
        frame_name="DAS_smartShift",
        frame_id_hex="0x12B",
        frame_id_dec=299,
        start_bit=0,
        bit_length=4,
        factor=1.0,
        offset=0.0,
        unit=""
    ),
}

# 档位枚举值
GEAR_VALUES = {
    "INVALID": 0,
    "P": 1,
    "R": 2,
    "N": 3,
    "D": 4
}

# FSD 状态枚举值
FSD_STATES = {
    "OFF": 0,
    "STANDBY": 1,
    "ACTIVE_AP": 2,
    "ACTIVE_FSD": 6,
    "ENGAGING": 7
}


# ============================================================================
# 数据类定义
# ============================================================================

@dataclass
class CANFrameLog:
    """CAN 帧日志记录"""
    timestamp: float
    frame_id_hex: str
    frame_id_dec: int
    data_hex: str
    signal_name: str
    signal_value_raw: int
    signal_value_scaled: float
    start_bit: int
    bit_length: int
    factor: float
    offset: float


@dataclass
class TripRecord:
    """单次行程记录"""
    trip_id: int
    start_time: str
    end_time: str
    fsd_mileage_km: float
    total_mileage_km: float
    fsd_duration_sec: float
    total_duration_sec: float
    frame_count: int


@dataclass
class StorageData:
    """持久化存储数据结构"""
    version: str
    last_updated: str
    total_fsd_mileage_km: float
    total_mileage_km: float
    total_fsd_duration_sec: float
    total_duration_sec: float
    trips: List[TripRecord]  # 只保留最近 5 次
    recent_frame_logs: List[CANFrameLog]  # 最近 N 帧


# ============================================================================
# FSD 里程追踪器主类
# ============================================================================

class FSDMileageTracker:
    """FSD 里程追踪器（支持自动换挡）"""
    
    MAX_TRIPS = 5  # 最多保留 5 次行程
    MAX_FRAME_LOGS = 1000  # 最多保留 1000 条帧记录
    
    def __init__(self, storage_file: str = "fsd_storage.json"):
        self.storage_file = storage_file
        self.data = self._load_storage()
        
        # 实时状态
        self.current_trip_start = None
        self.last_timestamp = None
        self.current_fsd_mileage = 0.0
        self.current_total_mileage = 0.0
        self.current_fsd_duration = 0.0
        self.current_total_duration = 0.0
        self.current_fsd_state = 0
        self.current_gear = 0
        self.current_speed = 0.0
        self.brake_pressed = False
        self.steering_angle = 0.0
        
        # 帧日志队列
        self.frame_logs = deque(maxlen=self.MAX_FRAME_LOGS)
        
        # 换挡状态机
        self.gear_shift_requested = None
        self.gear_shift_conditions_met = False
    
    def _load_storage(self) -> StorageData:
        """加载存储数据"""
        if os.path.exists(self.storage_file):
            try:
                with open(self.storage_file, 'r', encoding='utf-8') as f:
                    raw = json.load(f)
                    # 转换为数据类
                    trips = [TripRecord(**t) for t in raw.get('trips', [])]
                    frames = [CANFrameLog(**fr) for fr in raw.get('recent_frame_logs', [])]
                    
                    return StorageData(
                        version=raw.get('version', '2.0'),
                        last_updated=raw.get('last_updated', ''),
                        total_fsd_mileage_km=raw.get('total_fsd_mileage_km', 0.0),
                        total_mileage_km=raw.get('total_mileage_km', 0.0),
                        total_fsd_duration_sec=raw.get('total_fsd_duration_sec', 0.0),
                        total_duration_sec=raw.get('total_duration_sec', 0.0),
                        trips=trips[-self.MAX_TRIPS:],  # 只保留最近 5 次
                        recent_frame_logs=frames
                    )
            except Exception as e:
                print(f"⚠️  加载存储文件失败：{e}，将创建新文件")
        
        # 创建新存储
        return StorageData(
            version="2.0",
            last_updated=datetime.now().isoformat(),
            total_fsd_mileage_km=0.0,
            total_mileage_km=0.0,
            total_fsd_duration_sec=0.0,
            total_duration_sec=0.0,
            trips=[],
            recent_frame_logs=[]
        )
    
    def _save_storage(self):
        """保存存储数据"""
        self.data.last_updated = datetime.now().isoformat()
        self.data.trips = self.data.trips[-self.MAX_TRIPS:]  # 确保只保留 5 次
        self.data.recent_frame_logs = list(self.frame_logs)
        
        with open(self.storage_file, 'w', encoding='utf-8') as f:
            json.dump(asdict(self.data), f, indent=2, ensure_ascii=False)
    
    def process_can_frame(self, frame_id: int, data: bytes, timestamp: float, 
                          signal_name: str, signal_value: float,
                          start_bit: int = 0, bit_length: int = 8,
                          factor: float = 1.0, offset: float = 0.0):
        """
        处理 CAN 帧
        
        Args:
            frame_id: CAN 帧 ID（十进制）
            data: CAN 数据（8 字节）
            timestamp: 时间戳（秒）
            signal_name: 信号名称
            signal_value: 信号值（已缩放）
            start_bit: 起始位
            bit_length: 位长度
            factor: 缩放因子
            offset: 偏移量
        """
        # 记录帧信息
        frame_log = CANFrameLog(
            timestamp=timestamp,
            frame_id_hex=f"0x{frame_id:X}",
            frame_id_dec=frame_id,
            data_hex=data.hex().upper(),
            signal_name=signal_name,
            signal_value_raw=int(signal_value),
            signal_value_scaled=signal_value,
            start_bit=start_bit,
            bit_length=bit_length,
            factor=factor,
            offset=offset
        )
        self.frame_logs.append(frame_log)
        
        # 更新时间间隔
        delta_seconds = 0.0
        if self.last_timestamp is not None:
            delta_seconds = timestamp - self.last_timestamp
        self.last_timestamp = timestamp
        
        # 初始化行程
        if self.current_trip_start is None:
            self.current_trip_start = datetime.fromtimestamp(timestamp)
        
        # 根据信号类型更新状态
        self._update_state(signal_name, signal_value, delta_seconds)
        
        # 检查换挡条件
        self._check_gear_shift_conditions()
    
    def _update_state(self, signal_name: str, value: float, delta_seconds: float):
        """更新内部状态"""
        # 车速
        if signal_name == "DI_vehicleSpeed":
            speed = value * SIGNAL_DEFINITIONS["vehicle_speed"].factor
            self.current_speed = speed
            
            # 计算里程
            if delta_seconds > 0:
                delta_hours = delta_seconds / 3600.0
                distance = speed * delta_hours
                self.current_total_mileage += distance
                
                # 如果 FSD 激活，累加 FSD 里程
                if self.current_fsd_state == FSD_STATES["ACTIVE_FSD"]:
                    self.current_fsd_mileage += distance
                    self.current_fsd_duration += delta_seconds
                
                self.current_total_duration += delta_seconds
        
        # FSD 状态
        elif signal_name == "DAS_autopilotState":
            self.current_fsd_state = int(value)
        
        # 当前档位
        elif signal_name == "DIR_gear":
            self.current_gear = int(value)
        
        # 刹车踏板
        elif signal_name == "APP_sw050_driverPressedBrakePed":
            self.brake_pressed = bool(value)
        
        # 方向盘角度
        elif signal_name == "APP_sw011_scaSteerAngle":
            self.steering_angle = value * SIGNAL_DEFINITIONS["steering_angle"].factor
    
    def _check_gear_shift_conditions(self):
        """检查自动换挡条件"""
        if self.gear_shift_requested is None:
            return
        
        # 前进挡切换条件 (P/R/N -> D)
        if self.gear_shift_requested == "D":
            conditions = {
                "speed_zero": abs(self.current_speed) < 0.5,  # 速度接近 0
                "brake_pressed": self.brake_pressed,  # 踩下刹车
                "steering_centered": abs(self.steering_angle) < 10.0,  # 方向盘居中
                "gear_not_drive": self.current_gear != GEAR_VALUES["D"]
            }
            self.gear_shift_conditions_met = all(conditions.values())
        
        # 倒车挡切换条件 (P/N/D -> R)
        elif self.gear_shift_requested == "R":
            conditions = {
                "speed_zero": abs(self.current_speed) < 0.5,
                "brake_pressed": self.brake_pressed,
                "steering_centered": abs(self.steering_angle) < 10.0,
                "gear_not_reverse": self.current_gear != GEAR_VALUES["R"]
            }
            self.gear_shift_conditions_met = all(conditions.values())
        
        # 停车挡切换条件 (任何挡 -> P)
        elif self.gear_shift_requested == "P":
            conditions = {
                "speed_zero": abs(self.current_speed) < 0.5,
                "brake_pressed": self.brake_pressed,
                "gear_not_park": self.current_gear != GEAR_VALUES["P"]
            }
            self.gear_shift_conditions_met = all(conditions.values())
    
    def request_gear_shift(self, target_gear: str) -> Dict[str, Any]:
        """
        请求换挡
        
        Args:
            target_gear: 目标档位 ("P", "R", "N", "D")
        
        Returns:
            换挡结果字典
        """
        if target_gear not in GEAR_VALUES:
            return {
                "success": False,
                "error": f"无效档位：{target_gear}",
                "available_gears": list(GEAR_VALUES.keys())
            }
        
        self.gear_shift_requested = target_gear
        self._check_gear_shift_conditions()
        
        result = {
            "success": self.gear_shift_conditions_met,
            "target_gear": target_gear,
            "current_gear": self._get_gear_name(self.current_gear),
            "conditions": {
                "speed_zero": abs(self.current_speed) < 0.5,
                "brake_pressed": self.brake_pressed,
                "steering_centered": abs(self.steering_angle) < 10.0
            },
            "message": ""
        }
        
        if self.gear_shift_conditions_met:
            result["message"] = f"✅ 换挡条件满足，可以切换到 {target_gear} 挡"
            # 实际应用中这里会发送 CAN 帧执行换挡
            # self._send_gear_shift_command(target_gear)
        else:
            result["message"] = f"⏳ 等待换挡条件满足..."
        
        return result
    
    def _get_gear_name(self, gear_value: int) -> str:
        """获取档位名称"""
        for name, value in GEAR_VALUES.items():
            if value == gear_value:
                return name
        return "UNKNOWN"
    
    def end_trip(self) -> Optional[TripRecord]:
        """结束当前行程"""
        if self.current_trip_start is None:
            return None
        
        trip = TripRecord(
            trip_id=len(self.data.trips) + 1,
            start_time=self.current_trip_start.isoformat(),
            end_time=datetime.now().isoformat(),
            fsd_mileage_km=round(self.current_fsd_mileage, 3),
            total_mileage_km=round(self.current_total_mileage, 3),
            fsd_duration_sec=round(self.current_fsd_duration, 2),
            total_duration_sec=round(self.current_total_duration, 2),
            frame_count=len(self.frame_logs)
        )
        
        # 累加到总数据
        self.data.total_fsd_mileage_km += self.current_fsd_mileage
        self.data.total_mileage_km += self.current_total_mileage
        self.data.total_fsd_duration_sec += self.current_fsd_duration
        self.data.total_duration_sec += self.current_total_duration
        
        # 添加到行程列表（自动限制为最近 5 次）
        self.data.trips.append(trip)
        self.data.trips = self.data.trips[-self.MAX_TRIPS:]
        
        # 保存
        self._save_storage()
        
        # 重置当前行程
        self.current_trip_start = None
        self.current_fsd_mileage = 0.0
        self.current_total_mileage = 0.0
        self.current_fsd_duration = 0.0
        self.current_total_duration = 0.0
        
        return trip
    
    def get_report(self) -> str:
        """生成报告"""
        lines = [
            "=" * 60,
            "FSD 里程统计报告",
            "=" * 60,
            "",
            "📊 累计统计:",
            f"  总行驶里程：     {self.data.total_mileage_km:10.3f} km",
            f"  FSD 使用里程：   {self.data.total_fsd_mileage_km:10.3f} km ({self._calc_percent(self.data.total_fsd_mileage_km, self.data.total_mileage_km)})",
            f"  FSD 使用时间：   {self._format_duration(self.data.total_fsd_duration_sec)} ({self._calc_percent(self.data.total_fsd_duration_sec, self.data.total_duration_sec)})",
            "",
            "🚗 最近行程 (最多 5 次):",
        ]
        
        if not self.data.trips:
            lines.append("  暂无行程记录")
        else:
            for i, trip in enumerate(reversed(self.data.trips)):
                lines.append(f"  [{i+1}] 行程 #{trip.trip_id}")
                lines.append(f"      时间：{trip.start_time[:16]} ~ {trip.end_time[:16]}")
                lines.append(f"      FSD 里程：{trip.fsd_mileage_km:.3f} km / 总里程：{trip.total_mileage_km:.3f} km")
                lines.append(f"      FSD 时长：{self._format_duration(trip.fsd_duration_sec)}")
                lines.append("")
        
        lines.append("📡 最近 CAN 帧信息:")
        recent_frames = list(self.frame_logs)[-5:]
        if not recent_frames:
            lines.append("  暂无帧记录")
        else:
            for frame in reversed(recent_frames):
                lines.append(f"  帧 ID: {frame.frame_id_hex} ({frame.frame_id_dec})")
                lines.append(f"    信号：{frame.signal_name}")
                lines.append(f"    值：{frame.signal_value_scaled:.2f} (原始：{frame.signal_value_raw})")
                lines.append(f"    位置：bit {frame.start_bit}, 长度：{frame.bit_length}")
                lines.append(f"    标定：factor={frame.factor}, offset={frame.offset}")
                lines.append(f"    数据：{frame.data_hex}")
                lines.append("")
        
        lines.append("=" * 60)
        return "\n".join(lines)
    
    def _calc_percent(self, part: float, total: float) -> str:
        """计算百分比"""
        if total == 0:
            return "0.0%"
        return f"{(part / total * 100):.1f}%"
    
    def _format_duration(self, seconds: float) -> str:
        """格式化时长"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"


# ============================================================================
# 演示模式：模拟 CAN 数据
# ============================================================================

def run_demo():
    """运行演示模式"""
    print("🚀 启动 FSD 里程追踪器（演示模式）")
    print("=" * 60)
    
    tracker = FSDMileageTracker(storage_file="fsd_storage.json")
    
    # 模拟场景 1: FSD 激活行驶
    print("\n📍 场景 1: FSD 激活行驶...")
    base_time = time.time()
    
    for i in range(10):
        # 模拟车速 60 km/h
        tracker.process_can_frame(
            frame_id=599,  # 0x257
            data=b'\x58\x02\x00\x00\x00\x00\x00\x00',  # 600 * 0.01 = 6.0 km/h (示例)
            timestamp=base_time + i * 1.0,
            signal_name="DI_vehicleSpeed",
            signal_value=6000,  # 60.00 km/h
            start_bit=0,
            bit_length=16,
            factor=0.01,
            offset=0.0
        )
        
        # FSD 激活状态
        tracker.process_can_frame(
            frame_id=921,  # 0x399
            data=b'\x06\x00\x00\x00\x00\x00\x00\x00',
            timestamp=base_time + i * 1.0,
            signal_name="DAS_autopilotState",
            signal_value=6,  # ACTIVE_FSD
            start_bit=0,
            bit_length=4,
            factor=1.0,
            offset=0.0
        )
        
        # 当前档位 D
        tracker.process_can_frame(
            frame_id=264,  # 0x108
            data=b'\x04\x00\x00\x00\x00\x00\x00\x00',
            timestamp=base_time + i * 1.0,
            signal_name="DIR_gear",
            signal_value=4,  # D
            start_bit=0,
            bit_length=4,
            factor=1.0,
            offset=0.0
        )
    
    # 模拟场景 2: 停车并请求换 P 挡
    print("\n📍 场景 2: 停车并请求换 P 挡...")
    tracker.process_can_frame(
        frame_id=599,
        data=b'\x00\x00\x00\x00\x00\x00\x00\x00',
        timestamp=base_time + 11.0,
        signal_name="DI_vehicleSpeed",
        signal_value=0,
        start_bit=0,
        bit_length=16,
        factor=0.01,
        offset=0.0
    )
    
    tracker.process_can_frame(
        frame_id=1513,  # 0x5E9
        data=b'\x01\x00\x00\x00\x00\x00\x00\x00',
        timestamp=base_time + 11.0,
        signal_name="APP_sw050_driverPressedBrakePed",
        signal_value=1,  # 刹车踩下
        start_bit=0,
        bit_length=1,
        factor=1.0,
        offset=0.0
    )
    
    # 请求换 P 挡
    result = tracker.request_gear_shift("P")
    print(f"  换挡请求结果：{result['message']}")
    print(f"  当前条件：速度={abs(tracker.current_speed):.1f} km/h, "
          f"刹车={'踩下' if tracker.brake_pressed else '松开'}, "
          f"方向盘角度={tracker.steering_angle:.1f}°")
    
    # 结束行程
    print("\n🏁 结束行程...")
    trip = tracker.end_trip()
    if trip:
        print(f"  行程 #{trip.trip_id} 已保存")
        print(f"  FSD 里程：{trip.fsd_mileage_km:.3f} km")
        print(f"  总里程：{trip.total_mileage_km:.3f} km")
    
    # 打印报告
    print("\n" + tracker.get_report())
    
    # 保存最终状态
    tracker._save_storage()
    print(f"\n💾 数据已保存到：{tracker.storage_file}")


# ============================================================================
# 主函数
# ============================================================================

def main():
    parser = argparse.ArgumentParser(description="FSD 里程追踪器（支持自动换挡）")
    parser.add_argument("--demo", action="store_true", help="运行演示模式")
    parser.add_argument("--can-interface", type=str, default=None, 
                        help="CAN 接口名称（如 can0）")
    parser.add_argument("--storage", type=str, default="fsd_storage.json",
                        help="存储文件路径")
    parser.add_argument("--report", action="store_true", help="只显示报告")
    
    args = parser.parse_args()
    
    if args.report:
        tracker = FSDMileageTracker(storage_file=args.storage)
        print(tracker.get_report())
        return
    
    if args.demo:
        run_demo()
        return
    
    if args.can_interface:
        print(f"🔌 连接到 CAN 接口：{args.can_interface}")
        print("⚠️  需要安装 python-can 库并连接真实 CAN 设备")
        print("   使用 --demo 参数先查看演示效果")
        return
    
    # 默认显示帮助
    parser.print_help()


if __name__ == "__main__":
    main()
