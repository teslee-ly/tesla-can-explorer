# Tesla FSD 里程统计系统

> 基于 CAN 总线实时数据，精准统计 FSD (Full Self-Driving) 和 Autopilot 的使用里程与时长。

## 📋 目录

- [功能概述](#-功能概述)
- [系统架构](#-系统架构)
- [硬件要求](#-硬件要求)
- [软件依赖](#-软件依赖)
- [快速开始](#-快速开始)
- [配置说明](#-配置说明)
- [信号定义](#-信号定义)
- [输出报告](#-输出报告)
- [常见问题](#-常见问题)
- [扩展开发](#-扩展开发)

---

## 🎯 功能概述

本系统通过实时读取车辆 CAN 总线数据，实现以下核心功能：

### 核心能力
- ✅ **FSD 状态识别**: 精准识别 FSD 激活状态 (ACTIVE_FSD)
- ✅ **Autopilot 状态识别**: 识别基础 AP 和 FSD 所有自动驾驶模式
- ✅ **实时里程计算**: 基于车速和时间间隔累加行驶里程
- ✅ **双模式统计**: 分别统计总里程、FSD 里程、AP 里程
- ✅ **时长统计**: 记录各模式的累计使用时间
- ✅ **百分比分析**: 自动计算 FSD/AP 使用率
- ✅ **实时显示**: 终端实时刷新当前状态和统计数据
- ✅ **数据导出**: 支持 JSON/CSV 格式导出历史数据
- ✅ **演示模式**: 无需硬件即可模拟测试

### 应用场景
- 🚗 FSD 订阅用户：验证 FSD 使用价值
- 📊 车队管理：统计自动驾驶使用情况
- 🔧 研发测试：验证 FSD 功能覆盖率
- 📈 数据分析：分析驾驶行为模式

---

## 🏗️ 系统架构

```
┌─────────────────────────────────────────────────────────┐
│                    应用层 (Python)                       │
│  ┌─────────────┐  ┌──────────────┐  ┌───────────────┐  │
│  │ 状态检测模块 │  │ 里程计算模块  │  │  报告生成模块  │  │
│  └─────────────┘  └──────────────┘  └───────────────┘  │
└─────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────┐
│                   CAN 解析层 (cantools)                  │
│  ┌─────────────────────────────────────────────────┐    │
│  │              DBC 信号定义文件                     │    │
│  │  • DAS_autopilotState (FSD 状态)                 │    │
│  │  • DI_vehicleSpeed (车速)                        │    │
│  └─────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────┐
│                  驱动层 (python-can)                     │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────┐ │
│  │ Peak CAN │  │ Vector   │  │ SocketCAN│  │ Kvaser │ │
│  └──────────┘  └──────────┘  └──────────┘  └────────┘ │
└─────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────┐
│                    物理层 (OBD-II)                       │
│              Tesla Model 3/Y CAN 总线                    │
└─────────────────────────────────────────────────────────┘
```

---

## 🔌 硬件要求

### 必需设备
| 设备 | 说明 | 推荐型号 |
|------|------|----------|
| **CAN 接口** | 连接车辆 OBD-II 端口 | Peak PCAN-USB, Vector VN1610, Kvaser Leaf |
| **OBD-II 线缆** | 连接 CAN 接口与车辆 | Tesla 专用或标准 OBD-II 转接线 |
| **主机** | 运行统计程序 | Raspberry Pi 4 / 笔记本电脑 |

### 可选设备
- **GPS 模块**: 用于时间同步和位置记录
- **显示屏**: 实时显示统计数据
- **存储设备**: 长期保存历史数据

### 连接示意图
```
[Tesla OBD-II 端口] ←→ [CAN 接口] ←→ [USB] ←→ [运行主机]
     (驾驶位下方)        (PCAN-USB)          (Raspberry Pi/PC)
```

---

## 📦 软件依赖

### 系统要求
- Python 3.8+
- Linux (推荐 Ubuntu 20.04+) / macOS / Windows

### Python 包
```bash
pip install python-can cantools numpy pandas
```

### requirements.txt
```txt
python-can>=4.0.0
cantools>=39.0.0
numpy>=1.20.0
pandas>=1.3.0
```

### DBC 文件
需要 Tesla Model 3/Y 的 DBC 文件，包含以下关键信号：
- `DAS_status` frame: `DAS_autopilotState`
- `DI_speed` frame: `DI_vehicleSpeed`

> 💡 **提示**: 如无可用的 DBC 文件，可使用项目内置的简化版信号定义（适用于演示和基础功能）。

---

## 🚀 快速开始

### 1. 安装依赖
```bash
# 克隆项目（如有）
git clone <repository-url>
cd fsd-mileage-tracker

# 安装 Python 包
pip install -r requirements.txt
```

### 2. 演示模式（无需硬件）
立即体验系统功能，使用模拟数据：
```bash
python fsd_mileage_tracker.py --demo
```

**预期输出**:
```
╔══════════════════════════════════════════╗
║      FSD 里程统计系统 - 演示模式           ║
╚══════════════════════════════════════════╝

[INFO] 模拟 FSD 激活...
[12:34:56] 状态：🟢 FSD_ACTIVE | 车速：72.5 km/h
[12:34:57] 状态：🟢 FSD_ACTIVE | 车速：73.2 km/h
...

╔══════════════════════════════════════════╗
║            行程统计报告                   ║
╠══════════════════════════════════════════╣
║ 总行驶里程：       10.139 km             ║
║ FSD 使用里程：       7.917 km (78.1%)    ║
║ Autopilot 里程：     9.417 km (92.9%)    ║
║ FSD 使用时间：       00:07:30 (79.1%)    ║
║ AP 使用时间：        00:09:00 (94.7%)    ║
╚══════════════════════════════════════════╝
```

### 3. 实时模式（连接真实车辆）

#### Step 1: 配置 CAN 接口
```bash
# 查看可用 CAN 接口
ip link show | grep can

# 启动 CAN 接口 (SocketCAN)
sudo ip link set can0 up type can bitrate 500000
```

#### Step 2: 运行统计程序
```bash
python fsd_mileage_tracker.py --can-interface can0 --dbc-file tesla_model3.dbc
```

#### Step 3: 查看实时数据
程序将实时显示：
- 当前 FSD/AP 状态
- 实时车速
- 累计里程统计
- 状态切换事件

### 4. 后台运行（长期监控）
```bash
# 使用 nohup 后台运行
nohup python fsd_mileage_tracker.py --can-interface can0 --output-json data.json &

# 或使用 systemd 服务（推荐）
sudo systemctl enable fsd-tracker
sudo systemctl start fsd-tracker
```

---

## ⚙️ 配置说明

### 命令行参数

| 参数 | 说明 | 默认值 | 示例 |
|------|------|--------|------|
| `--demo` | 启用演示模式 | `False` | `--demo` |
| `--can-interface` | CAN 接口名称 | `None` | `--can-interface can0` |
| `--dbc-file` | DBC 文件路径 | `None` | `--dbc-file tesla.dbc` |
| `--output-json` | JSON 输出文件 | `None` | `--output-json data.json` |
| `--output-csv` | CSV 输出文件 | `None` | `--output-csv data.csv` |
| `--interval` | 数据记录间隔 (秒) | `1` | `--interval 0.5` |
| `--verbose` | 详细日志输出 | `False` | `--verbose` |

### 配置文件 (可选)
创建 `config.yaml` 进行高级配置：

```yaml
# config.yaml
can:
  interface: can0
  bitrate: 500000
  dbc_file: tesla_model3.dbc

tracking:
  interval: 1.0
  min_speed_threshold: 0.5  # 最低车速阈值 (km/h)

output:
  json_file: data/tracking.json
  csv_file: data/tracking.csv
  report_interval: 300  # 每 5 分钟输出一次报告

alerts:
  fsd_available_notify: true
  low_speed_warning: false
```

使用配置文件运行：
```bash
python fsd_mileage_tracker.py --config config.yaml
```

---

## 📡 信号定义

### FSD 状态信号
**Frame**: `DAS_status` (0x2B5)  
**Signal**: `DAS_autopilotState`  
**起始位**: bit 0  
**位长度**: 4 bits  
**Factor**: 1.0  
**Offset**: 0.0  
**单位**: 枚举值

| 值 | 状态 | 说明 |
|----|------|------|
| 0 | `STANDBY` | 系统待机 |
| 1 | `AVAILABLE` | AP 可用 |
| 2 | `ACTIVE_AP` | Autopilot 激活 |
| 3 | `ENGAGING` | 正在介入 |
| 4 | `UNAVAILABLE` | 系统不可用 |
| 5 | `WARNING` | 警告状态 |
| **6** | **`ACTIVE_FSD`** | **FSD 激活** ⭐ |
| 7 | `FAULT` | 系统故障 |

### 车速信号
**Frame**: `DI_speed` (0x118)  
**Signal**: `DI_vehicleSpeed`  
**起始位**: bit 0  
**位长度**: 16 bits  
**Factor**: 0.01  
**Offset**: 0.0  
**单位**: km/h  
**精度**: 0.01 km/h  
**范围**: 0 - 655.35 km/h

### 时间间隔计算原理

```python
# 时间间隔基于 CAN 帧的时间戳差值
delta_t = timestamp_current_frame - timestamp_last_frame  # 单位：秒

# 转换为小时 (用于里程计算)
delta_hours = delta_t / 3600.0

# 里程计算公式
distance_km = speed_kmh * delta_hours
```

**示例**:
- 当前帧时间戳：`1779257029.219` 秒
- 上一帧时间戳：`1779257028.219` 秒
- 时间间隔：`1.0` 秒 = `0.0002778` 小时
- 车速：`80` km/h
- 行驶距离：`80 × 0.0002778 = 0.0222` km = `22.2` 米

### 帧数据记录格式

系统会记录每一帧的完整信息，包括：

```json
{
  "timestamp": 1779257029.2198997,
  "frame_id_hex": "0x2B5",
  "frame_id_dec": 693,
  "data_hex": "0600000000000000",
  "signal_name": "DAS_autopilotState",
  "signal_value_raw": 6,
  "signal_value_scaled": 6.0,
  "start_bit": 0,
  "bit_length": 4,
  "factor": 1.0,
  "offset": 0.0
}
```

**字段说明**:
- `frame_id_hex/dec`: 帧 ID (十六进制/十进制)
- `data_hex`: 原始数据 (8 字节 HEX 格式)
- `signal_value_raw`: 从 CAN 数据中提取的原始整数值
- `signal_value_scaled`: 应用 factor/offset 后的物理值
- `start_bit`: 信号起始位 (从 LSB 开始计数)
- `bit_length`: 信号位长度
- `factor/offset`: 缩放因子和偏移量

### 备用信号
如主信号不可用，可使用以下备用信号：

| 信号名称 | Frame | 说明 |
|----------|-------|------|
| `DI_uiSpeed` | `DI_uiSpeed` | UI 显示车速 |
| `APP_sw213_autopilotIntState` | `APP_autopilot` | AP 内部状态 |
| `PM_a111_vehicleSpeed` | `PM_speed` | 动力模块车速 |

---

## 📊 输出报告

### 终端实时报告
```
╔══════════════════════════════════════════╗
║            行程统计报告                   ║
╠══════════════════════════════════════════╣
║ 开始时间：2024-01-15 08:30:00            ║
║ 结束时间：2024-01-15 09:45:00            ║
║ 行程时长：00:01:15:00                    ║
╠══════════════════════════════════════════╣
║ 总行驶里程：       85.432 km             ║
║ FSD 使用里程：       62.187 km (72.8%)   ║
║ Autopilot 里程：     78.921 km (92.4%)   ║
╠══════════════════════════════════════════╣
║ FSD 使用时间：       00:52:30 (70.0%)    ║
║ AP 使用时间：        01:08:45 (91.7%)    ║
╠══════════════════════════════════════════╣
║ 平均车速 (FSD):      71.2 km/h           ║
║ 最高车速 (FSD):      118.5 km/h          ║
║ 状态切换次数：        12 次               ║
╚══════════════════════════════════════════╝
```

### JSON 输出示例
```json
{
  "trip_id": "20240115_083000",
  "start_time": "2024-01-15T08:30:00Z",
  "end_time": "2024-01-15T09:45:00Z",
  "total_distance_km": 85.432,
  "fsd_distance_km": 62.187,
  "fsd_percentage": 72.8,
  "ap_distance_km": 78.921,
  "ap_percentage": 92.4,
  "fsd_duration_seconds": 3150,
  "ap_duration_seconds": 4125,
  "events": [
    {
      "timestamp": "2024-01-15T08:35:22Z",
      "event": "FSD_ACTIVATED",
      "speed_kmh": 65.3,
      "location": {"lat": 37.4219, "lon": -122.0840}
    },
    {
      "timestamp": "2024-01-15T08:52:10Z",
      "event": "FSD_DEACTIVATED",
      "reason": "USER_INTERVENTION",
      "speed_kmh": 72.1
    }
  ]
}
```

### CSV 输出示例
```csv
timestamp,total_distance,fds_distance,ap_distance,fsd_state,speed_kmh,event
2024-01-15T08:30:00,0.0,0.0,0.0,STANDBY,0.0,TRIP_START
2024-01-15T08:35:22,5.23,0.0,0.0,ACTIVE_FSD,65.3,FSD_ACTIVATED
2024-01-15T08:40:00,10.87,4.52,4.52,ACTIVE_FSD,72.1,
2024-01-15T08:52:10,22.45,15.33,16.89,STANDBY,72.1,FSD_DEACTIVATED
```

---

## ❓ 常见问题

### Q1: 没有 DBC 文件怎么办？
**A**: 可以使用内置的简化信号映射（演示模式已包含），或联系 Tesla 开发者社区获取 DBC 文件。部分开源项目也提供了 Tesla DBC 文件。

### Q2: 支持哪些 Tesla 车型？
**A**: 理论上支持所有配备 AP/FSD 硬件的 Tesla 车型（Model S/3/X/Y），但不同年份和 MCU 版本的信号可能略有差异，需调整 DBC 文件。

### Q3: 数据准确性如何保证？
**A**: 
- 车速信号来自车辆 CAN 总线，与仪表盘显示一致
- 里程计算采用高精度时间戳（毫秒级）
- 建议定期校准时间同步

### Q4: 能否在行车过程中运行？
**A**: 可以，但请注意：
- 使用专用设备固定安装
- 不要分散驾驶员注意力
- 遵守当地法律法规

### Q5: 数据存储在哪里？
**A**: 默认不保存历史数据，如需保存请指定 `--output-json` 或 `--output-csv` 参数。

### Q6: FSD 订阅用户和买断用户有区别吗？
**A**: 无区别，系统仅统计 CAN 总线上的实际激活状态，与授权方式无关。

### Q7: 如何处理信号丢失或错误？
**A**: 系统内置容错机制：
- 信号丢失时暂停里程累计
- 异常值过滤（如车速 > 300 km/h）
- 自动重连 CAN 总线

---

## 🔧 扩展开发

### 添加新信号
编辑 `signal_definitions.py`:
```python
SIGNALS = {
    'fsd_state': {
        'frame': 'DAS_status',
        'signal': 'DAS_autopilotState',
        'values': {'ACTIVE_FSD': 6}
    },
    # 添加新信号...
}
```

### 集成 GPS 定位
```python
import gpsd

def get_location():
    packet = gpsd.getcurrent()
    return {'lat': packet.lat, 'lon': packet.lon}
```

### 接入云端数据库
```python
import requests

def upload_to_cloud(data):
    response = requests.post(
        'https://api.example.com/tracking',
        json=data,
        headers={'Authorization': 'Bearer YOUR_TOKEN'}
    )
```

### 开发 Web 仪表盘
使用 Flask/Django 构建可视化界面：
```python
from flask import Flask, render_template, jsonify

app = Flask(__name__)

@app.route('/api/stats')
def get_stats():
    return jsonify(current_statistics)

@app.route('/')
def dashboard():
    return render_template('dashboard.html')
```

### 添加告警功能
```python
def check_alerts(current_state):
    if current_state['fsd_available'] and not current_state['fsd_active']:
        send_notification("FSD 可用，尚未激活！")
    
    if current_state['duration'] > 7200:  # 连续使用 2 小时
        send_notification("建议休息，注意交通安全")
```

---

## 📝 版本历史

| 版本 | 日期 | 更新内容 |
|------|------|----------|
| v1.0.0 | 2024-01-15 | 初始版本，支持基础 FSD 里程统计 |
| v1.1.0 | TBD | 增加 GPS 定位、云端同步 |
| v1.2.0 | TBD | Web 仪表盘、多车支持 |

---

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

1. Fork 本项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

---

## 📄 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件

---

## ⚠️ 免责声明

- 本工具仅供学习和研究使用
- 请勿在驾驶过程中操作本系统
- 作者不对任何直接或间接损失负责
- 使用本工具请遵守当地法律法规
- 修改车辆系统可能影响保修政策

---

## 📞 联系方式

- **Issue 追踪**: [GitHub Issues](https://github.com/yourusername/fsd-mileage-tracker/issues)
- **讨论区**: [GitHub Discussions](https://github.com/yourusername/fsd-mileage-tracker/discussions)
- **邮箱**: your.email@example.com

---

## 🙏 致谢

感谢以下开源项目：
- [python-can](https://github.com/hardbyte/python-can)
- [cantools](https://github.com/eerimoq/cantools)
- [Tesla CAN 社区](https://github.com/commaai/opendbc)

---

**⭐ 如果这个项目对你有帮助，请给个 Star！**

*最后更新：2024-01-15*
