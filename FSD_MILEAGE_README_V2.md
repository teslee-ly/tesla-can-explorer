# FSD 里程统计与自动换挡系统

> **版本**: 2.0  
> **作者**: Tesla CAN Analysis Team  
> **功能**: 统计 FSD 使用里程、记录 CAN 帧详情、自动换挡控制

---

## 🎯 功能概述

本系统实现了以下核心功能：

1. **FSD 里程统计** - 精确计算 FSD 激活状态下的行驶里程
2. **智能存储管理** - 只保留总量和最近 5 次行程，避免磁盘爆满
3. **CAN 帧详细记录** - 记录每帧的 ID、位位置、值、标定参数
4. **自动换挡控制** - 基于车速、刹车、方向盘角度的安全换挡逻辑
5. **时间间隔计算** - 基于 CAN 帧时间戳差值精确计算里程

---

## 🏗️ 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                     应用层 (Application)                      │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │ FSD 里程统计  │  │ 自动换挡控制  │  │ 行程管理     │       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
├─────────────────────────────────────────────────────────────┤
│                    CAN 解析层 (CAN Parser)                    │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │ 信号解析      │  │ 时间戳处理    │  │ 帧日志记录    │       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
├─────────────────────────────────────────────────────────────┤
│                    驱动层 (Driver Layer)                      │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │ python-can   │  │ JSON 存储     │  │ 配置管理     │       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
├─────────────────────────────────────────────────────────────┤
│                    物理层 (Physical Layer)                    │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │ CAN 接口设备   │  │ OBD-II 线缆    │  │ Tesla 车辆    │       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
└─────────────────────────────────────────────────────────────┘
```

---

## 🔌 硬件要求

| 设备 | 型号推荐 | 说明 |
|------|----------|------|
| CAN 接口 | Peak PCAN-USB, Vector VN1610, Kvaser Leaf | 支持 CAN FD 更佳 |
| OBD-II 线缆 | Tesla Model 3/Y 专用 | 连接车辆诊断口 |
| 主机 | Raspberry Pi 4, NVIDIA Jetson, x86 工控机 | 运行 Python 环境 |

### 硬件连接示意图

```
┌─────────────┐     USB/CAN      ┌─────────────┐
│   Tesla     │ ◄══════════════► │  CAN 接口    │
│  OBD-II 端口 │                  │  (PCAN 等)    │
└─────────────┘                  └──────┬──────┘
                                        │ USB
                                        ▼
                               ┌─────────────┐
                               │   主机      │
                               │ (树莓派等)   │
                               └─────────────┘
```

---

## 📦 软件依赖

### Python 包

```bash
pip install python-can cantools pyyaml
```

### DBC 文件

需要 Tesla Model 3/Y 的 DBC 文件用于准确解析信号：
- `tesla_model3_mcu2.dbc`
- `tesla_model3_mcu3.dbc`

---

## 🚀 快速开始

### 1. 演示模式（无需硬件）

```bash
python fsd_mileage_tracker_v2.py --demo
```

**输出示例**:
```
🚀 启动 FSD 里程追踪器（演示模式）
============================================================

📍 场景 1: FSD 激活行驶...

📍 场景 2: 停车并请求换 P 挡...
  换挡请求结果：✅ 换挡条件满足，可以切换到 P 挡
  当前条件：速度=0.0 km/h, 刹车=踩下，方向盘角度=0.0°

🏁 结束行程...
  行程 #1 已保存
  FSD 里程：0.150 km
  总里程：0.150 km
```

### 2. 实时模式（连接 CAN 设备）

```bash
python fsd_mileage_tracker_v2.py --can-interface can0
```

### 3. 查看报告

```bash
python fsd_mileage_tracker_v2.py --report
```

---

## ⚙️ 配置说明

### 命令行参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--demo` | 运行演示模式 | False |
| `--can-interface` | CAN 接口名称 | None |
| `--storage` | 存储文件路径 | `fsd_storage.json` |
| `--report` | 只显示报告 | False |

### 存储结构

`fsd_storage.json` 文件格式：

```json
{
  "version": "2.0",
  "last_updated": "2026-05-20T06:07:04.499762",
  "total_fsd_mileage_km": 125.67,
  "total_mileage_km": 450.23,
  "total_fsd_duration_sec": 36000.0,
  "total_duration_sec": 54000.0,
  "trips": [
    {
      "trip_id": 5,
      "start_time": "2026-05-20T06:00:00",
      "end_time": "2026-05-20T06:30:00",
      "fsd_mileage_km": 25.5,
      "total_mileage_km": 30.2,
      "fsd_duration_sec": 1800.0,
      "total_duration_sec": 1800.0,
      "frame_count": 5400
    }
    // 只保留最近 5 次行程
  ],
  "recent_frame_logs": [
    {
      "timestamp": 1779257224.4979162,
      "frame_id_hex": "0x257",
      "frame_id_dec": 599,
      "data_hex": "5802000000000000",
      "signal_name": "DI_vehicleSpeed",
      "signal_value_raw": 6000,
      "signal_value_scaled": 60.0,
      "start_bit": 0,
      "bit_length": 16,
      "factor": 0.01,
      "offset": 0.0
    }
    // 最多保留 1000 条帧记录
  ]
}
```

---

## 📡 信号定义

### 关键信号表

| 信号名称 | 帧名 | 帧 ID | 起始位 | 位长度 | Factor | Offset | 单位 |
|----------|------|-------|--------|--------|--------|--------|------|
| `DI_vehicleSpeed` | DI_speed | 0x257 | 0 | 16 | 0.01 | 0.0 | km/h |
| `DAS_autopilotState` | DAS_status | 0x399 | 0 | 4 | 1.0 | 0.0 | - |
| `DIR_gear` | DIR_torque | 0x108 | 0 | 4 | 1.0 | 0.0 | - |
| `APP_sw050_driverPressedBrakePed` | APP_alertLog | 0x5E9 | 0 | 1 | 1.0 | 0.0 | - |
| `APP_sw011_scaSteerAngle` | APP_alertLog | 0x5E9 | 0 | 16 | 0.1 | 0.0 | deg |
| `DAS_autoshiftUpcomingDirection` | DAS_smartShift | 0x12B | 0 | 4 | 1.0 | 0.0 | - |

### FSD 状态枚举

| 值 | 状态 | 说明 |
|----|------|------|
| 0 | OFF | FSD 关闭 |
| 1 | STANDBY | 待机状态 |
| 2 | ACTIVE_AP | Autopilot 激活 |
| 6 | **ACTIVE_FSD** | **FSD 激活** |
| 7 | ENGAGING | 正在接入 |

### 档位枚举

| 值 | 档位 | 说明 |
|----|------|------|
| 0 | INVALID | 无效 |
| 1 | P | 停车挡 |
| 2 | R | 倒车挡 |
| 3 | N | 空挡 |
| 4 | D | 前进挡 |

---

## 📊 输出报告

### 终端报告

```
============================================================
FSD 里程统计报告
============================================================

📊 累计统计:
  总行驶里程：     450.230 km
  FSD 使用里程：   125.670 km (27.9%)
  FSD 使用时间：   02:30:45 (18.5%)

🚗 最近行程 (最多 5 次):
  [1] 行程 #5
      时间：2026-05-20T06:00 ~ 2026-05-20T06:30
      FSD 里程：25.500 km / 总里程：30.200 km
      FSD 时长：00:30:00

  [2] 行程 #4
      ...

📡 最近 CAN 帧信息:
  帧 ID: 0x257 (599)
    信号：DI_vehicleSpeed
    值：60.00 (原始：6000)
    位置：bit 0, 长度：16
    标定：factor=0.01, offset=0.0
    数据：5802000000000000
============================================================
```

### JSON 导出

```bash
cat fsd_storage.json | jq '.trips'
```

### CSV 导出（扩展功能）

```python
import csv
import json

with open('fsd_storage.json', 'r') as f:
    data = json.load(f)

with open('trips.csv', 'w', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(['Trip ID', 'Start Time', 'FSD Mileage', 'Total Mileage', 'FSD %'])
    for trip in data['trips']:
        fsd_pct = (trip['fsd_mileage_km'] / trip['total_mileage_km'] * 100) if trip['total_mileage_km'] > 0 else 0
        writer.writerow([trip['trip_id'], trip['start_time'], 
                        trip['fsd_mileage_km'], trip['total_mileage_km'], 
                        f"{fsd_pct:.1f}%"])
```

---

## 🔄 自动换挡逻辑

### 换挡条件

#### 前进挡 (P/R/N → D)
- ✅ 车速 < 0.5 km/h（静止）
- ✅ 刹车踏板踩下
- ✅ 方向盘角度 < 10°（居中）
- ✅ 当前不在 D 挡

#### 倒车挡 (P/N/D → R)
- ✅ 车速 < 0.5 km/h（静止）
- ✅ 刹车踏板踩下
- ✅ 方向盘角度 < 10°（居中）
- ✅ 当前不在 R 挡

#### 停车挡 (任意挡 → P)
- ✅ 车速 < 0.5 km/h（静止）
- ✅ 刹车踏板踩下
- ✅ 当前不在 P 挡

### 使用示例

```python
from fsd_mileage_tracker_v2 import FSDMileageTracker

tracker = FSDMileageTracker()

# 请求换到 D 挡
result = tracker.request_gear_shift("D")
print(result)
# {'success': True, 'target_gear': 'D', 'message': '✅ 换挡条件满足，可以切换到 D 挡'}

# 请求换到 P 挡
result = tracker.request_gear_shift("P")
if result['success']:
    print("执行换挡操作...")
    # 实际应用中这里发送 CAN 帧
else:
    print(f"等待条件：{result['conditions']}")
```

---

## 🔧 扩展开发

### 1. 集成真实 CAN 设备

```python
import can

# 初始化 CAN 总线
bus = can.interface.Bus(channel='can0', bustype='socketcan')

tracker = FSDMileageTracker()

for msg in bus:
    # 解析 CAN 帧
    frame_id = msg.arbitration_id
    data = msg.data
    timestamp = msg.timestamp
    
    # 根据帧 ID 和信号定义解析
    # ...
    
    tracker.process_can_frame(
        frame_id=frame_id,
        data=data,
        timestamp=timestamp,
        signal_name="DI_vehicleSpeed",
        signal_value=raw_value,
        start_bit=0,
        bit_length=16,
        factor=0.01,
        offset=0.0
    )
```

### 2. 云端同步

```python
import requests

def upload_to_cloud(storage_file, api_url, api_key):
    with open(storage_file, 'r') as f:
        data = json.load(f)
    
    headers = {'Authorization': f'Bearer {api_key}'}
    response = requests.post(api_url, json=data, headers=headers)
    
    if response.status_code == 200:
        print("✅ 数据已同步到云端")
    else:
        print(f"❌ 同步失败：{response.text}")
```

### 3. Web 仪表盘（Flask 示例）

```python
from flask import Flask, jsonify, render_template

app = Flask(__name__)

@app.route('/api/stats')
def get_stats():
    tracker = FSDMileageTracker()
    return jsonify({
        'total_fsd_mileage': tracker.data.total_fsd_mileage_km,
        'total_mileage': tracker.data.total_mileage_km,
        'fsd_percentage': (tracker.data.total_fsd_mileage_km / 
                          tracker.data.total_mileage_km * 100)
    })

@app.route('/')
def dashboard():
    return render_template('dashboard.html')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
```

---

## ❓ 常见问题

### Q1: 为什么只保留 5 次行程？
**A**: 为了避免长期运行后磁盘空间耗尽。总量数据会永久累加，只有详细行程记录限制为最近 5 次。

### Q2: 时间间隔如何计算？
**A**: 基于连续 CAN 帧的时间戳差值：`Δt = t_current - t_last`（秒），然后转换为小时计算里程。

### Q3: 如何增加存储的行程数量？
**A**: 修改 `FSDMileageTracker.MAX_TRIPS` 常量（默认 5）。

### Q4: 自动换挡是否安全？
**A**: ⚠️ **警告**: 当前代码仅做演示，实际换挡需要严格的安全验证和车辆授权。请勿在未授权情况下向车辆发送控制指令。

### Q5: 支持哪些 Tesla 车型？
**A**: 目前支持 Model 3/Y (MCU2/MCU3)，其他车型需要对应的 DBC 文件和信号定义。

### Q6: 如何处理 CAN 帧丢失？
**A**: 系统会检测时间戳跳跃，如果 Δt > 1 秒会发出警告但不影响累计数据。

### Q7: 可以实时显示 FSD 使用率吗？
**A**: 可以，使用 `--report` 参数或集成 Web 仪表盘实现实时监控。

---

## ⚠️ 免责声明

1. **仅供研究学习**: 本代码仅用于 CAN 总线分析和学习目的
2. **禁止非法使用**: 请勿用于破解、篡改车辆控制系统
3. **安全风险**: 自动换挡功能存在安全风险，生产环境需额外验证
4. **法律合规**: 使用前请确保符合当地法律法规和车辆保修条款

---

## 📝 更新日志

### v2.0 (2026-05-20)
- ✅ 新增自动换挡控制逻辑
- ✅ 优化存储管理（只保留最近 5 次行程）
- ✅ 完善 CAN 帧记录（ID、位、值、标定参数）
- ✅ 改进时间间隔计算精度

### v1.0 (2026-05-19)
- ✅ 基础 FSD 里程统计
- ✅ CAN 帧解析和记录
- ✅ 演示模式

---

## 📞 联系方式

如有问题或建议，请提交 Issue 或 Pull Request。

---

**Happy Coding! 🚗💨**
