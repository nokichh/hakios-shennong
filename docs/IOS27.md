# iOS 27.2 (`24B119`) on Xiaomi 14 Pro (`shennong`, SM8650)

Kernel branch: [`nokichh/hakios-xnu-kernel` (`shennong-ios27`)](https://github.com/nokichh/hakios-xnu-kernel/tree/shennong-ios27).

## Boot & memory layout

- **13.0 GiB contiguous RAM**: `xnuloader` reports `0x8c0000000–0xc00000000` (`13,312 MiB`). Build `loader.efi` with `LOADER_CFLAGS="-DMAX_MEM_SIZE=0x3C0000000ULL"`.
- **Kernel VA stability**: pass `vm_compression_limit=131072` (2.0 GiB cap) to prevent `physmap` + `compressor` from starving `kmem_data_shared_range`.
- **Firmware staging (RAM-only)**: pack audio, haptic RichTap (`rtp183/181/166.bin`), and SM8650 sensor configs into POSIX ustar `fw-shennong-v4.tar` and append it right after `system27-prune-bt2.apfs` (`fw_tar_off=0x<hex_size>`).

## Verified boot-args (`scripts/run-ios27-patha.sh`)

```text
vm_compression_limit=131072 island=2868 metal_m2v=1 fb_panel_hz=120 fb_hz=120 gpu_ccu_flush=0 gpu_push_ms=4 gpu_track_flush=1 surf_unlock_flush=1 fb_queue=1 gpu_fair_ms=10 tu_debug=sysmem thermal=1 gov_no_turbo=1 gov_hint_pct=70 gov_th_trip=850 gov_th_floor_mhz=2000 sgpu_speed=10 sgpu_touch_max=6 sgpu_th_trip=820 torch=3 torch_ma=100 torch_max_s=60 haptic=4 haptic_mv=2000 bl_trace=1 fw_tar_off=0xff3f7000 battmgr=1 adsp=1 adsp_step=11 adsp_keep=1 adsp_pause=500 sound=4 sound_rpc=0 bt=4 sensors=1 exec_deny=none
```

## Brightness & CoreBrightness (iOS 27.2)

- Kernel side: `drivers/board/backlight.c` (`backlight=2` in `dts/shennong/board.dts`, MIPI DCS `0x51`, `25..4095`, 2 bytes MSB first).
- Userspace side: `components/brightness/inject_brightness.c` (`libhakios-brightness.dylib`):
  - Hooks `setProperty:withKey:andDisplay:` (iOS 27.2 selector) and `registerNotificationBlock:forProperties:` on `BrightnessSystemClient` / `BrightnessSystem`.
  - Returns `@YES` for `CBBrightnessControlAvailable`, `CBAutoBrightnessAvailable`, `DisplayBrightness2Available`, `DisplayBrightnessAuto2Available`, and `1.0f` for `DisplayBrightnessFactor`.
  - Pushes initial availability notifications onto the main queue so Control Center's `DisplayModule` enables the slider immediately.
  - Verified live on `shennong` (`011820-run.log.live`): Control Center slider changes real panel brightness.

## Power daemons

`com.apple.PerfPowerServices.plist`, `com.apple.PerfPowerServicesExtended.plist`, and `com.apple.batterytrapd.plist` are merged into `System/Library/xpc/launchd.plist`, and `exec_deny=none` allows `PerfPowerServices` (~4.1–4.7 s CPU on iOS 27.2). `Settings → Battery` loads without infinite spinner; historical graphs remain empty on fresh RAM-only boots.
