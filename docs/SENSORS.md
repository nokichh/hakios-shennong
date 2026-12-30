# SM8650 Sensors (`sensorspd` FastRPC)

All 7 SM8650 sensors run simultaneously alongside `audiopd`, `bt=4`, `haptic=4`, and `PerfPowerServices`:

- **Transport**: `drivers/board/adsp_sm8650.c` + `drivers/board/fastrpc.c` (stream `0x1004`, mask `0x80`, RAM-only persist store for `mnt/vendor/persist/sensors/` with `fwrite` method 5 served in `out_sizes()`).
- **Firmware tar (`fw-shennong-v4.tar`, supplied by user)**: `rtp183/181/166.bin`, SM8650 `sensors/vendor/etc/sensors/config/*.json`, `json.lst`, `hals.conf`, `sns_reg_config`, and `soc0/*`.
- **Live sensors (verified in `001155` / `011820`)**:
  - `lsm6dso` accelerometer (`52 Hz`, `HIGH_PERF`)
  - `lsm6dso` gyroscope (`52 Hz`, `HIGH_PERF`)
  - `ak0991x` magnetometer (`50 Hz`, `LOW_POWER`)
  - `TCS3720ALSPRX` ambient light (`event 1025`, 68 B / 16 floats — currently reports constant `0.000` lux; polling / calibration work pending)
  - `XiaoMi(V1.6)` proximity (`far ↔ near` verified)
  - `QTI` pedometer
  - `XiaoMi(V5.4)` pick-up gesture
