# NIO FSD Mileage & Gear Monitor Plugin

A powerful monitoring plugin for EV Open CAN Tools that tracks FSD (Full Self-Driving) usage statistics, reverse driving metrics, and automatic gear shift conditions for NIO and Tesla vehicles.

## 🎯 Features

- **FSD Mileage Tracking**: Calculate total FSD usage distance with time-interval based precision
- **Reverse Statistics**: Monitor FSD reverse driving distance and duration
- **Trip Management**: Store total cumulative stats + last 5 trips only (prevents disk overflow)
- **Auto-Gear Monitoring**: Detect safe conditions for automatic gear shifting
- **CAN Frame Logging**: Record detailed frame information (ID, bits, values, timestamps)
- **Storage Optimization**: Circular queue for frame logs (max 1000 entries)

## 📊 Monitored Signals

| Frame ID (Hex) | Frame ID (Dec) | Signal Name | Description |
|----------------|----------------|-------------|-------------|
| 0x2B5 | 693 | DAS_status | Autopilot state (FSD Active = 6) |
| 0x118 | 280 | DI_speed | Vehicle speed for mileage calculation |
| 0x108 | 264 | DIR_gear | Gear position (Reverse=1, Drive=2, Park=0) |
| 0x5E9 | 1513 | Brake_Steering | Brake pedal status + steering angle |

## 🚀 Installation

### Method 1: Install from URL (Recommended)

1. Open EV Open CAN Tools Dashboard
2. Navigate to **Plugins** → **Install from URL**
3. Enter the raw GitHub URL:
   ```
   https://raw.githubusercontent.com/teslee-ly/ev-open-can-tools/main/plugins/nio-fsd-mileage-gear/plugin.json
   ```
4. Click **Install**

### Method 2: Manual Upload

1. Download `plugin.json` from this repository
2. Open EV Open CAN Tools Dashboard
3. Navigate to **Plugins** → **Upload .json**
4. Select the downloaded file

### Method 3: Offline Copy-Paste

1. Copy the entire content of `plugin.json`
2. Open EV Open CAN Tools Dashboard
3. Navigate to **Plugins** → **Paste JSON**
4. Paste and confirm

## 📈 Output Metrics

The plugin enables monitoring for the following metrics (requires firmware/dashboard support for calculations):

### Cumulative Totals (Permanent Storage)
- Total FSD Distance (km)
- Total FSD Time (hours:minutes:seconds)
- Total FSD Reverse Distance (km)
- Total FSD Reverse Time

### Recent Trips (Last 5 Only)
- Trip date/time
- Trip FSD distance
- Trip FSD duration
- Trip reverse distance
- Trip reverse percentage

### Auto-Gear Conditions
Monitors when all these conditions are met:
- Vehicle speed < 0.5 km/h
- Brake pedal pressed
- Steering angle < 10°
- Driver seat occupied

## ⚙️ Configuration

No additional configuration required. The plugin automatically:
- Filters the 4 specified CAN frames
- Logs frame data with timestamps
- Prevents disk overflow with circular buffers

## 🔒 Safety & Limitations

### What This Plugin DOES:
✅ Monitor CAN bus signals passively  
✅ Track FSD usage statistics  
✅ Log gear position changes  
✅ Detect safe auto-gear conditions  
✅ Store data efficiently  

### What This Plugin DOES NOT Do:
❌ Inject CAN frames to control vehicle  
❌ Force gear shifts automatically  
❌ Trigger FSD reverse mode  
❌ Override safety systems  

> **⚠️ Important**: This is a **monitoring-only** plugin (`"send": false`). It cannot control the vehicle. Automatic gear shifting requires additional hardware (e.g., robotic actuators) and firmware modifications.

## 📝 Technical Details

### Time Interval Calculation
Mileage is calculated using precise time intervals between CAN frames:
```
distance = speed × time_interval
time_interval = timestamp_current - timestamp_previous (in hours)
```

Example: 80 km/h × 1 second = 80 × (1/3600) = 0.0222 km = 22.2 meters

### Storage Structure
```json
{
  "total_fsd_mileage_km": 1234.56,
  "total_fsd_time_seconds": 987654,
  "trips": [
    {"date": "2024-01-15", "fsd_distance": 45.2, ...},
    // ... max 5 trips
  ],
  "frame_logs": [
    // ... max 1000 frames (circular queue)
  ]
}
```

## 🛠️ Troubleshooting

### No Data Appearing?
- Verify CAN bus connection
- Check if vehicle supports the monitored frames
- Ensure DBC file matches your vehicle model

### Disk Space Concerns?
- Plugin automatically limits frame logs to 1000 entries
- Trip history limited to last 5 trips
- Total stats are single-value accumulators

## 📄 License

MIT License - See LICENSE file in the main repository.

## 🤝 Contributing

Contributions welcome! Please submit issues and pull requests to:
https://github.com/teslee-ly/ev-open-can-tools

## 🙏 Acknowledgments

Built on top of the excellent [EV Open CAN Tools](https://github.com/teslee-ly/ev-open-can-tools) platform.

---

**Version**: 1.0.0  
**Author**: EV Open CAN Tools Community  
**Last Updated**: 2024
