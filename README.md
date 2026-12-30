# HakiOS on Xiaomi 14 Pro (`shennong`, SM8650)

**iOS 27.2 (`24B119`, `xnu-12377.121.6`)** running natively in **RAM-only** mode on a real **Xiaomi 14 Pro (`shennong`, Snapdragon 8 Gen 3, Adreno 750, WCN7850, 1440×3200 LTPO)** via [`nokichh/hakios-xnu-kernel` (`shennong-ios27`)](https://github.com/nokichh/hakios-xnu-kernel/tree/shennong-ios27).

Nothing is flashed to UFS: `fastboot boot resident.img` stages the APFS images and firmware tarball strictly in RAM, and a reboot returns cleanly to Android.

**Contents:** [Status](#status) · [Latest verified metrics](#latest-verified-metrics) · [Repository layout](#repository-layout) · [Quick start](#quick-start) · [Open items](#open-items)

## Status

| Subsystem | Status | Verified details (real device, Dec 2026) |
| --- | --- | --- |
| Boot / RAM window | **works** | `LOADER_CFLAGS="-DMAX_MEM_SIZE=0x3C0000000ULL"` (**13.0 GiB** contiguous `0x8c0000000–0xc00000000`) + `vm_compression_limit=131072` |
| Display / 120 Hz | **works** | LTPO command-mode panel, zero-copy dual-VIG scanout (`fb_queue=1 fb_panel_hz=120 fb_hz=120`), locked **117.9–118.8 fps**, `0` frames `>20 ms` (run `004328`) |
| GPU / Metal | **works** | Adreno 750 (`adreno_a750.c`) + `metal2vulkan`/Turnip (`tu_debug=sysmem`, `gpu_track_flush=1`, `surf_unlock_flush=1`) — artifacts eliminated |
| Dynamic Island | **works** | Interactive iPhone 18 Pro Max (`island=2868`), aligned (`island_y=-4.5`, `pill_y=6.0`) |
| Brightness (Control Center) | **works** | MIPI DCS `0x51` (`backlight=2`, `25..4095`, 2 B MSB first) + `libhakios-brightness.dylib` (`setProperty:withKey:andDisplay:`, `CBBrightnessControlAvailable`/`CBAutoBrightnessAvailable`/`DisplayBrightnessFactor`); physical dimming confirmed (run `011820`) |
| Touch / Buttons | **works** | Synaptics S3910 SPI (`synaptics.c`), PMIC power & volume-up buttons |
| Wi-Fi | **works** | WCN7850 / `ath12k` (`wifi_wcn7850.c`), `en0` joined at -43 dBm, VHT MCS 7/8 |
| Bluetooth | **works** | WCN7850 UART H4 Stage 3D (`bt_wcn7850.c`, `bt=4`), pairing & A2DP audio (e.g., JBL Flip 5) verified |
| Audio | **works** | Stereo CS35L43 (`0x40`/`0x42`) + ADSP/AudioReach (`sound=4 sound_rpc=0`) and Bluetooth A2DP |
| Flashlight | **works** | PM8550 (`0x1ee`) dual-LED ch `0+1` (`torch=3 torch_ma=100 torch_max_s=60`), `/dev/hakios-torch` |
| Haptics | **works** | HAP525 SPMI v7 (`haptic=4 haptic_mv=2000`), RichTap `rtp183`/`rtp181`/`rtp166` peak-scaled `1200–6000 mV` |
| Battery / Power | **works** | `battmgr=1` telemetry; `PerfPowerServices`, `batterytrapd`, `batteryintelligenced` enabled (`exec_deny=none`, `Settings → Battery` loads) |
| Sensors (7 SM8650) | **works** | `adsp_sm8650.c` + `fastrpc.c` (stream `0x1004`, RAM-only registry + `fwrite` method 5): `lsm6dso` accel/gyro, `ak0991x` mag, `TCS3720ALSPRX` ALS, proximity (`near ↔ far` verified), pedometer, pickup |
| Thermals | **works** | `sgpu_th_trip=820`, `gov_th_trip=850`: idle `53.2–54.7 °C` (run `011820`), active `59.2 °C` (`004328`) |
| Auto-brightness (`TCS3720`) | **in progress** | Sensor reports `0.000` in current `on_change` mode (`event 1025`, 16 floats identical) |
| Camera / Face ID | **next** | SM8650 camera bring-up + front-camera Face ID emulation next |
| Cellular / GNSS / Apple Pay | **not yet** | Out of scope for current RAM-only bring-up |

## Latest verified metrics

- **`001155-run.log`**: all 7 SM8650 sensors + Bluetooth (`bt=4`) + stereo audio + HAP525 RichTap haptics (24 plays) + `PerfPowerServices` running simultaneously (`7951` reports, `0` refused).
- **`004328-run.log.live`**: `117.9–118.8 fps` locked, longest frame `9 ms`, `0` frames `>20 ms`, `59.2 °C`, no GPU corruption artifacts.
- **`011820-run.log.live`**: Control Center brightness slider verified physically on panel (`backlight: dcs: ok=1`), `fastrpc` `fwrite` (method 5) working, proximity (`near ↔ far`, 13 events) & pickup (8 events) working, idle `gpu 54.7 °C / cpu 53.2 °C`.

## Repository layout

- `dts/shennong/` — board & SoC device tree files (`board.dts`, `soc.dtsi`, `README.md`), synced from `hakios-xnu-kernel`.
- `scripts/run-ios27-patha.sh` — verified RAM-only launcher (`fastboot boot resident.img` + `system27-prune-bt2.apfs` + `fw-shennong-v4.tar`).
- `docs/IOS27.md` — architecture notes, RAM window (`13.0 GiB`), `vm_compression_limit=131072`, and firmware staging.
- `docs/SENSORS.md` — SM8650 `sensorspd` FastRPC, `fw-shennong-v4.tar` layout, and sensor bring-up status.
- `docs/CAMERA-TABLES.md` — SM8650 camera sensor notes (reference for upcoming camera & Face ID work).
- `docs/LICENSES.md`, `LICENSE`, `NOTICE.md` — GPL-3.0-or-later license and upstream credits.

## Quick start

1. Build kernel & userspace from [`nokichh/hakios-xnu-kernel` (`shennong-ios27`)](https://github.com/nokichh/hakios-xnu-kernel/tree/shennong-ios27) (see its `Documentation/building.md` for toolchain prerequisites).
2. Rebuild `loader.efi` / `resident.img` with `LOADER_CFLAGS="-DMAX_MEM_SIZE=0x3C0000000ULL"`.
3. Stage your own iOS 27.2 (`24B119`) APFS system image, `root26-darwin.apfs`, and `fw-shennong-v4.tar` (no Apple files, firmware, or keys are distributed in this repo).
4. Run `scripts/run-ios27-patha.sh` with the phone in Android (`adb`) or fastboot.

## Open items

- **Camera + Face ID**: port SM8650 camera capture and front-camera Face ID emulation.
- **Auto-brightness (`TCS3720ALSPRX`)**: decode/enable dynamic lux reporting (currently emits constant `0.000`).
- **Settings → Display & Brightness**: slider row not yet shown in the Settings pane (Control Center slider works).
- **Settings icons**: `Bluetooth` and `Battery` list row icons render blank (symbols exist in `CoreGlyphsPrivate`/`CoreGlyphs`).
- **Battery graphs**: `Settings → Battery` loads, graphs stay empty on fresh RAM-only boots (`Not Enough Data Points`).
- **`fastrpc` `method 33`** (rename) and missing `sns_tilt_sw_disabled.json` / `sx937x_1.json`.
- **`safetyalertsd`** crash loop (`signal 6`).
- **Timer traps**: port `hm_now()` guard (`~77k/s` trapped reads).

## Credits & license

GPL-3.0-or-later. Based on [`oosexgang/hakios-xnu-kernel`](https://github.com/oosexgang/hakios-xnu-kernel), with device groundwork credited to [`mariqnetr/hakios-shennong`](https://github.com/mariqnetr/hakios-shennong) and reference architecture from [`melvincarroz/ios-hyper`](https://github.com/melvincarroz/ios-hyper). No firmware, IPSW, Apple data, or private keys are included.
