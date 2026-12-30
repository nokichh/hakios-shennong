# iOS 27.2 (`24B119`, `xnu-12377.121.6`) on Xiaomi 14 Pro (`shennong`)

This port runs **iOS 27.2 (`24B119`, `xnu-12377.121.6`)** natively on the **Xiaomi 14 Pro** (`shennong`, SM8650, Adreno 750 `0x43051401`, WCN7850, `1440×3200` LTPO panel) on top of [oosexgang/hakios-xnu-kernel](https://github.com/oosexgang/hakios-xnu-kernel) (`common` @ `d07af09f`).

- **Kernel & userland fork**: [nokichh/hakios-xnu-kernel — branch `shennong-ios27`](https://github.com/nokichh/hakios-xnu-kernel/tree/shennong-ios27) (commit `f17cb23c`)
- **Device package (`board.dts` / `soc.dtsi`)**: [`darwin27/dts/shennong/`](../darwin27/dts/shennong/)
- **RAM-only launcher**: [`darwin27/run-ios27-patha.sh`](../darwin27/run-ios27-patha.sh)
- **Safety**: strictly RAM-only (`fastboot boot resident.img`, `system27-prune.apfs` + `fw-audio.tar` in RAM). No partitions are flashed.

## Subsystem status (verified on hardware, Dec 30 2026, run `172759`)

| Subsystem | Status | Verified evidence / notes |
|---|---|---|
| Boot chain | **works** | Mu-Silicium UEFI → `xnuloader` (`MAX_MEM_SIZE=0x3C0000000ULL`, **13.0 GiB** contiguous window `0x8c0000000–0xc00000000`) → `xnu-12377.121.6`, 8 cores, RAM-only |
| Display / 120 Hz | **works** | Command-mode LTPO panel, 6 `lowdma` zero-copy dual-VIG scanout slots (`fb_queue=1 fb_panel_hz=120 fb_hz=120`). Peak **118.9 fps** (`119` frames in `1000 ms`, max `12 ms`, `0 >20 ms`) |
| GPU / Metal | **works** | Adreno 750 (`adreno_a750.c`) + `metal2vulkan`/Turnip (`tu_debug=sysmem`), **0** `SMMU REFUSED` in run `172759` |
| Dynamic Island | **works** | Real interactive iPhone 18 Pro Max (`island=2868`) via `components/island/sb_island.m` + `darwin/userland/mg_extra.c` |
| Touch / Buttons | **works** | Synaptics S3910 SPI (`synaptics.c`), PMIC power & volume-up buttons |
| Brightness | **works** | DCS command-mode backlight (`backlight=2`, `25..4095`) |
| Wi-Fi | **works** | WCN7850 / `ath12k` (`wifi_wcn7850.c`), joined **952 s** at **-43 dBm**, VHT MCS 7/8, **31,493 TX (0 failed)** / **334,339 RX**, `0` dropped unciphered |
| Flashlight | **works** | PM8550 (`0x1ee`) dual-LED ch `0+1` (`torch=3 torch_ma=100 torch_max_s=60`), `/dev/hakios-torch`, Control Center dimming confirmed |
| Haptics | **works** | HAP525 SPMI v7 (`haptic=4 haptic_mv=2000`), `/dev/hakios-haptic`, plays `3..9` (`2400–3300 mV`, `63–64 ms`), confirmed |
| ADSP / Battery | **works** | SM8650 ADSP remoteproc (`adsp_sm8650.c`), `battmgr` reporting `82% → 66%`, `3887–4014 mV`, `37.0–42.9 C` |
| Stereo speakers | **works** | CS35L43 (`0x40`/`0x42`) + AudioReach/GPR (`sound=4 sound_rpc=0`), **8,400,640 frames / 20,215 writes, 0 dropped**, 250 periods back from DSP (`max wait 22 ms`) |
| Memory stability | **works** | Run `172759` (~28.5 min): **0** `MiniIOSurface: no memory`, **0** `ramfs` alloc failures, **0** Jetsam kills, **0** panics |
| Bluetooth | **not yet** | Planned next (`WCN7850`, `qupv3_se14_4uart`, GPIO 17) |
| Speaker protection | **missing fw** | `amp-B.wr` / `amp-T.wr` not bundled |

## Key fixes discovered during bring-up

### 1. Unlocking 13.0 GiB RAM (fixing Jetsam `code 0x4`)
With the default `MAX_MEM_SIZE = 0x1F0000000ULL` (7.75 GiB) in `arch/arm64/boot/src/conventions.h`, the `4.12 GiB` RAM disks left under `3.4 GiB` for XNU and userspace, causing Jetsam (`OS_REASON_JETSAM`, `JETSAM_REASON_MEMORY_VMPAGESHORTAGE`) to kill `backboardd` during Safari + torch use (run `165058`).

`xnuloader`'s `oem memmap` on `shennong` shows **13,312 MiB (13.0 GiB)** contiguous conventional RAM at `0x8c0000000–0xc00000000`, and `BOOTSTRAP_TABLE_SIZE` (`36` pages) already covers up to `16 GiB`. Rebuilding `loader.efi` with:

```bash
LOADER_CFLAGS="-DMAX_MEM_SIZE=0x3C0000000ULL" arch/arm64/boot/build.sh
python3 arch/arm64/boot/mkpayload.py -o usb-payload.bin --usb loader.efi=arch/arm64/boot/loader.efi
python3 arch/arm64/boot/mkboot.py --board shennong -p usb-payload.bin -o resident.img
```

unlocks the full `13.0 GiB` window.

### 2. Fixing `kmem_data_shared_range` starvation (`vm_compression_limit=131072`)
Without `ARM_LARGE_MEMORY`, XNU's kernel VA space is ~48 GiB (`zones 12G`, `gIOKitPageableFixed 1536M`, `kmem_io 1024M`, plus `physmap` and `compressor` which both scale with `max_mem`). Raising `max_mem` from `7.75 GiB` to `13.0 GiB` grew `physmap` by `+5.25 GiB` and `compressor` by `+5.25 GiB`, shrinking `kmem_data_shared_range` from `4471M` (log `121726`) to ~`880M`. At `t = 203 s` (run `171619`), both `MiniIOSurface` and `ramfs` failed allocations with **2.9 GiB physical RAM still free** and `compressor = 0 MB`.

Adding `vm_compression_limit=131072` (`131072 × 16 KiB = 2.0 GiB` compressor pool cap) returned ~11 GiB of VA to the kernel ranges and eliminated all allocation failures (run `172759`).

### 3. Audio firmware staging via `oem ramdisk append`
Packing `fw-audio/*` into a POSIX ustar archive (`fw-audio.tar`, ~35 MiB) and appending it right after `system27-prune.apfs` via `fastboot oem ramdisk append` + `fastboot stage` avoids `PAYLOAD_MAX_SIZE` (`64 MiB`) and fastboot's single-download 4 GiB limit. `adsp_sm8650.c` reads it zero-copy via `tar_image_file()` at `fw_tar_off=0x<hex_size>`.

## Verified boot-args

```text
vm_compression_limit=131072 island=2868 metal_m2v=1 fb_panel_hz=120 fb_hz=120 gpu_ccu_flush=0 gpu_push_ms=4 fb_queue=1 tu_debug=sysmem torch=3 torch_ma=100 torch_max_s=60 haptic=4 haptic_mv=2000 fw_tar_off=0xff359000 battmgr=1 adsp=1 adsp_step=11 adsp_keep=1 adsp_pause=500 sound=4 sound_rpc=0
```

## Known remaining issues
- `Preferences` (Settings) occasionally launches slowly or hits watchdog `0x8badf00d`.
- Bluetooth (`WCN7850` UART) is not ported yet (`bluetoothd: No bluetooth on this device`).
- `safetyalertsd` crash loop (`signal 6`, `NSInvalidArgumentException`).
- `native-metal: no-copy buffer refused` falls back to copy buffer (`ERROR_INVALID_EXTERNAL_HANDLE`).
- `amp-B.wr` / `amp-T.wr` speaker protection firmware is not bundled.
- No firmware, IPSW, Apple data, or `identity.h` are included in this repository.
