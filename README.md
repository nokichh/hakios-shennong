# HackiOS on the Xiaomi 14 Pro (shennong, Snapdragon 8 Gen 3)

## New: iOS 27.2 (`24B119`, `xnu-12377.121.6`) — RAM-only port working!

> **Latest verified build (Dec 30 2026, run `172759`, ~28.5 min):** **iOS 27.2 (`24B119`)** runs natively on a real **Xiaomi 14 Pro (`shennong`, SM8650, Adreno 750, WCN7850)** via [nokichh/hakios-xnu-kernel (`shennong-ios27`)](https://github.com/nokichh/hakios-xnu-kernel/tree/shennong-ios27) (commit `f17cb23c`). Full write-up, DTS package, launcher, and metrics: **[docs/IOS27.md](docs/IOS27.md)** · [`darwin27/`](darwin27/).
>
> - **RAM window**: `LOADER_CFLAGS="-DMAX_MEM_SIZE=0x3C0000000ULL"` (**13.0 GiB** contiguous) + `vm_compression_limit=131072` (fixes `kmem_data_shared_range` starvation and Jetsam `code 0x4`).
> - **Display / GPU / UI**: **120 Hz** LTPO (`118.9 fps` peak, `0` frames `>20 ms`), Adreno 750 `metal2vulkan`/Turnip (`0` `SMMU REFUSED`), interactive **iPhone 18 Pro Max Dynamic Island (`2868`)**, brightness (`backlight=2`), Synaptics S3910 touch.
> - **Connectivity & peripherals**: **Wi-Fi** (WCN7850/`ath12k`, 952 s joined, -43 dBm, 31,493 TX / 0 failed, 334,339 RX), **flashlight** (PM8550 dual-LED `ch 0+1`), **haptics** (HAP525 SPMI v7), **battery** (`battmgr`), **stereo speakers** (CS35L43 + ADSP/AudioReach, `8,400,640` frames, `0` dropped).
> - **Open issues**: Bluetooth not yet ported, Settings (`Preferences`) occasional slow launch / `0x8badf00d`, `safetyalertsd` crash loop, missing `amp-B.wr`/`amp-T.wr` protection firmware.

---

## Legacy / fallback: iOS 16.5 port

> **Fork of [mariqnetr/hakios-shennong](https://github.com/mariqnetr/hakios-shennong)** (`nokichh/hakios-shennong`), maintained and tested on a real Xiaomi 14 Pro (`shennong`) with additional GPU/display stability fixes and verified RAM-boot workflow.

### Changes in this fork (`nokichh/hakios-shennong`)
- **Adreno 750 (`A7XX`) Control Center / GMEM fix (`scripts/fix-mesa-a7xx.py`)**: updates `tools/mesa/freedreno-darwin.patch` (`fd6_draw.cc`) to emit `FD6_WAIT_FOR_IDLE | FD6_WAIT_FOR_ME | FD6_FLUSH_CCU_COLOR | FD6_FLUSH_CACHE | FD6_INVALIDATE_CACHE` before every `fb_read` draw on `CHIP >= A7XX`. Fixes Control Center vibrancy/blur diagonal corruption and UI freeze in native GMEM mode without `FD_MESA_DEBUG=sysmem` or `glfetch=0`.
- **Table-free camera build fallback (`port/xnu/files/bsd/dev/shennong_camera.c`)**: guards `shennong_ovx9000.h` / `shennong_s5kjn1.h` with `__has_include` so the kernel compiles out of the box when proprietary sensor tables are omitted (`cam=` becomes a no-op until headers are provided per [docs/CAMERA-TABLES.md](docs/CAMERA-TABLES.md)).
- **`configd` + Wi-Fi verification & build script wiring**: wires `scripts/fix-mkjobs.py` and `scripts/fix-mesa-a7xx.py` into `scripts/build-ios.sh` / `scripts/build-gl.sh`. Verified live `configd` service creation for `en0`, Control Center Wi-Fi toggle, and `Settings > Wi-Fi` scanning (`SCAN_REQ`/`SCAN_RESULT` discovering 2.4/5 GHz networks).
- **Verified RAM-only `xl run` boot-args**:
  - Pass `fb_dyn=0` to prevent `fb_dyn=2` from stopping `SCAN_TEAR_AUTOREFRESH` (`fb_sync off`) across warm `xl run` reboots (which froze the command-mode OLED panel on an old frame while the RAM framebuffer kept updating).
  - Pass `fb_gpu=1 fb_flip=1 fb_dpu_scale=1 cpu_dvfs=0 thermal=1 thermal_batt=45` for hardware scaling/page-flip smooth UI without CPU pixel-copy bottlenecks (`xl screenshot` assumes 1440×3200 stride `5760` at `0xFC400000`, so omit `fb_dpu_scale=1` when capturing host screenshots).
  - Recommended test line (`< 480` char budget):
    `bootcpu=7 cpus=8 cpufreq=1 cpu_dvfs=0 thermal=1 thermal_batt=45 syna_touch=1 mg_reset=1 battmgr=1 fb_panel_hz=120 fb_hz=120 fb_threads=4 fb_dyn=0 fb_gpu=1 fb_flip=1 fb_dpu_scale=1 gpu=1 sgpu_dcvs=1 gpu_recover=1 wifi=1 wifi_ba=1 wifi_wide=1 wlan=13 wlan_driver=1 wlan_pause=0 wifi_station=1 wlan_fw=amss_lf.bin wlan_m3=m3_lf.bin wlan_board2=board2_lf.bin`

This repository builds **iOS 16.5 on a Xiaomi 14 Pro** (`shennong`, SM8650-AB, Adreno 750, 1440×3200 LTPO panel) on top of
[hackios-xnu-kernel](https://github.com/oosexgang/hackios-xnu-kernel) (`d82c64a3`). Nothing is flashed for the RAM-boot
workflow (`fastboot boot`), and a reboot brings Android back cleanly.

> **Honest status in this fork (verified on real phone, Dec 2026):** boots cleanly to iOS 16.5 Home Screen with 120 Hz display,
> touch, buttons, Adreno 750 GL UI (including Control Center blur fix), battery % display, and live Wi-Fi network scanning (`Settings > Wi-Fi`).
> Upstream drivers for Bluetooth, brightness/ALS, haptics, gyro/sensors, speakers, sideloading, and flash storage are included in code
> but **not yet enabled/verified in this fork's live build**; cellular modem, GNSS/location, Apple ID/activation, and camera tables are not working/not started.

**Contents:** [Subsystem status](#what-works) · [What does not work](#what-does-not-work-yet) ·
[What needs doing](#what-needs-doing) · [Quick start](#quick-start) · [Repository layout](#repository-layout) ·
[What is not included](#what-is-not-included) · [Documentation](#documentation) · [Contributing](#contributing) · [Licence](#licence)

---

## What works

"Boot-arg" is a kernel argument that switches the driver on or tunes it (most drivers are opt-in). Status below reflects
**what has actually been tested on the phone in this fork** vs upstream code not yet verified here.

| Area | State (this fork) | Notes |
|---|---|---|
| **Boot chain** | **works** | Mu-Silicium UEFI → HackiOS `xnuloader` → XNU, 8 cores (`bootcpu=7 cpus=8`), RAM-only via `fastboot boot` |
| **Display** | **works** | Command-mode DSI panel at 120 Hz (`fb_panel_hz=120 fb_hz=120`); use `fb_dyn=0 fb_gpu=1 fb_flip=1 fb_dpu_scale=1` for hardware scaling and to prevent warm-reboot `SCAN_TEAR_AUTOREFRESH` freezes |
| **Touch** | **works** | Synaptics TCM over SPI (`syna_touch=1`), multi-touch & Face-ID gestures (`mg_reset=1`) |
| **Buttons** | **works** | Power and volume buttons |
| **CPU** | **works** | EPSS frequency control (`cpufreq=1`, `cpu_dvfs=0` recommended for UI smoothness) |
| **Thermal** | **works** | `shennong_thermal.c` (`thermal=1 thermal_batt=45`) capping CPU/GPU/battery temperatures |
| **GPU / Metal** | **partly** | Adreno 750 GL/CoreAnimation works (with `scripts/fix-mesa-a7xx.py` Control Center GMEM fix, `sgpu_dcvs=1`, `gpu_recover=1`); full `hakios-metal` app coverage not yet tested here |
| **Wi-Fi** | **partly** | WCN7850 (`ath12k` / LinuxKPI) + `configd` + `wifid`: live network scanning in `Settings > Wi-Fi` and Control Center toggle verified; AP join/DHCP traffic not yet tested here |
| **Battery and charging** | **partly** | `battmgr=1` reports battery percentage & charging indicator in status bar; Xiaomi fast-charge (`xm_fast=1`) not tested here |
| **Brightness** | not tested here | `ShennongBacklight.cpp` (`bright=1`) & `src/als/` exist from upstream, not built/tested in our image yet |
| **Bluetooth** | not tested here | `shennong_bt.c` (`bt=4 ufs=2`) & `src/bluetooth/` / `fix-userland-bt.py` exist from upstream, not enabled in `root.apfs` yet |
| **Haptics** | not tested here | `shennong_haptic.c` (`haptic=4`) exists from upstream, not enabled/tested yet |
| **Sensors (gyro / ALS)** | not tested here | `shennong_snsrpc.c` (`snsrpc=1 gyro=1`) & `src/als/shennong_motion.c` exist from upstream, not enabled/tested yet |
| **Sound (speakers)** | not tested here | Upstream ADSP + CS35L43 driver (`adsp_step=11 sound=4`) exists, not enabled/tested yet |
| **Flashlight** | not tested here | Upstream `shennong_torch.c` exists, not enabled/tested yet |
| **Flash storage / APFS-rw** | not tested here | RAM-only workflow used; flash `var_apfs` not tested here |
| **Sideloading / Boot menu / Files over USB** | not tested here | `src/sideload`, `scripts/build-install.sh`, `tools/usbfs` exist from upstream, not tested here |

## What does not work (yet)

| Area | State | What is known |
|---|---|---|
| **Cameras** | **partial** | The wide sensor streams: first photo through CSIPHY 3 (C-PHY) → CSID → IFE → memory, delivered to iOS's Camera app (`/dev/redwood-camera`). Mode 9 (1920×1080) is the default and works. **Mode 1 (4096×3072 RAW10 @ 30) comes up dark or corrupt in some starts** (root cause not found). The ultra-wide and telephoto (S5KJN1) deliver frames but are still being cropped, padded and colour-tuned. **Front camera, video recording, and a real ISP pipeline (colour, noise, 3A) are not done**; autofocus is the lens-motor driver only |
| **Microphones** | in progress | `mic=1` (read-only look at the path) and `mic=2` (codec on SoundWire, chip ID read) exist. No capture yet |
| **Cellular modem / SIM** | not started | Next after the DSPs below |
| **cDSP** | not started | Roadmap order: microphones → cDSP → modem |
| **GNSS, NFC, UWB, fingerprint reader** | not started | |
| **Hardware video codecs** | not started | |
| **Wired audio / call audio paths** | not started | only the speaker path is done |
| **USB host / OTG, DisplayPort** | not started | the USB-C port is used for the loader's fastboot link and `usbfs` only |
| **Suspend / deep idle, charging while the system is "off"** | not covered | nothing handles them yet; behaviour is unknown |
| **Wi-Fi upload speed** | limited | around 12 Mbit/s up when last investigated; cause not found |
| **Long-lived installed use** | not hardened | the usual way to run is a time-limited RAM session; the installed boot exists but is lightly used |
| **Naming** | cosmetic debt | the userland still carries `redwood` names (`/redwood/bin`, `RedwoodMetal.bundle`, `redwood_*.c`), inherited from the POCO X5 Pro port this one grew from; see `docs/TODO.md` |

## What needs doing

Roughly in the order that unblocks the most:

1. **Microphones** — finish the SoundWire codec bring-up and route capture through the same AudioReach graph code as playback.
2. **Camera quality** — find why mode 1 comes up dark (candidates: sensor tables, MIPI rate, IFE line mode), add a real ISP step (or CPU debayer with proper tuning from the camtuning files, `tools/camtuning36.py`), bring up the front camera, video.
3. **cDSP, then the modem** — the remote-processor boot code from the ADSP work is the template; modem needs QMI/RIL-level glue on the iOS side that does not exist.
4. **Rename the port off `redwood`** (user-facing names to `shennong`/`hakios`), one `system.apfs` rebuild.
5. **Wi-Fi upload throughput** and power saving.
6. **Make the installed boot a daily-driver**: suspend/resume, charging UI when off, a way to update without a PC.
7. **Verification on more phones**: only one Xiaomi 14 Pro (HyperOS `OS3.0.308.0.WNBCNXM`) was used. Other SM8650 phones should be close (the UEFI base is the OnePlus 13R's, same SoC), but nothing here was tested on them.

More small items are in [docs/TODO.md](docs/TODO.md) and in the "known issues" of each area in
[docs/SUBSYSTEMS.md](docs/SUBSYSTEMS.md).

---

## Quick start

You need a **Xiaomi 14 Pro with an unlocked bootloader**, a Mac or Linux machine, a USB-C cable, Podman or Docker, and
about 40 GB free. Full steps, flags and caveats: [docs/BUILD-AND-RUN.md](docs/BUILD-AND-RUN.md). In short:

```sh
# 1. the tree: upstream HackiOS with the port's files copied over it
./apply.sh hackios

# 2. get what is not in this repo off YOUR phone (see "What is not included"):
#    the phone's UEFI drivers (tools/fvextract.py + tools/mkbinaries.py inside that tree), its device tree (/sys/firmware/fdt),
#    firmware from the vendor partitions

# 3. build (in containers): UEFI, kernel + loader, iOS images (iOS 16.5 comes from Apple's CDN to your disk)
bash scripts/build-uefi.sh
bash scripts/build-kernel.sh
bash scripts/build-ios.sh        # or scripts/build-gl.sh for the Mesa/Metal userland

# 4. boot it
./xl enter                       # phone into the resident loader (fastboot protocol over USB)
./xl ramdisk flash               # (once) the big system image
XL_SECS=120 XL_CMDLINE="-v bootcpu=7 cpus=8 cpufreq=1 syna_touch=1 fb_phone=2796 ..." ./xl run
```

The scripts were written for the author's layout (`~/tmp/shennong`, with `port/` next to the scripts) and expect to be run
from the repository root; they have been adapted to this layout but **not re-run since**. Read the header of each script
first. Treat them as documentation that happens to run.

## Repository layout

| Path | What |
|---|---|
| `port/` | The port itself: every file it adds or changes, in the final state, laid out like upstream `hackios-xnu-kernel` (`xnu/files/bsd/dev/shennong_*.c`, `xnuloader/`, `uefi/files/Platforms/Xiaomi/shennongPkg`, `wifi/lx12`, `tools/usbfs`, ...). Based on upstream commit `d82c64a3` |
| `apply.sh` | Clones upstream, checks out the base commit, copies `port/` over it |
| `docs/` | [ARCHITECTURE](docs/ARCHITECTURE.md), [BUILD-AND-RUN](docs/BUILD-AND-RUN.md), [SUBSYSTEMS](docs/SUBSYSTEMS.md), [DEBUGGING](docs/DEBUGGING.md), plus the original bring-up notes (`TODO.md`, `sideload.md`, `apfs-rw.md`, `xm-map.txt`) |
| `scripts/` | Container build scripts (UEFI, kernel, iOS images, Mesa/Metal userland, install image) and helpers that read data off the phone |
| `src/apfs-rw/` | Writable APFS: the author's newer working copy with host-side tests. The kernel's copy is in `port/xnu/files/bsd/miscfs/apfs` and may lag behind it |
| `src/init-mg/`, `src/als/`, `src/battery/`, `src/bluetooth/`, `src/sideload/`, `src/gpustress/`, `src/ksu-module/` | Early init, light/motion helpers, battery-health notifier, Bluetooth glue, TrollStore boot helper, GPU stress app, KernelSU module that collects data on the phone |
| `tools/` | GPU report, sparse-image maker, camera tuning decoder, amplifier firmware extractor, thermal-policy unit test |

## What is not included

No Apple files and no vendor binaries.

* **Qualcomm/Xiaomi UEFI drivers** extracted from the phone's `uefi_a` partition, and the byte-patched copies of some
  of them. What the byte patches do is described in `port/uefi/files/Binaries/shennong/README.md` and in
  [docs/SUBSYSTEMS.md](docs/SUBSYSTEMS.md#uefi-and-early-boot). Re-extract them from your own phone.
* The **camera sensors' register tables** (`shennong_ovx9000.h`, `shennong_s5kjn1.h`) and the C-PHY settings, taken from the
  phone's camera module files: [docs/CAMERA-TABLES.md](docs/CAMERA-TABLES.md) says what to provide. The camera driver does not
  build without them.
* The phone's **device tree** (`shennong.dtb`): take it from `/sys/firmware/fdt` on your own phone.
* **Firmware** (GPU, ADSP, audio, camera tuning, modem, Wi-Fi/Bluetooth) and partition dumps: pull them from your own
  phone with `scripts/get-*.sh`.
* **iOS itself**: the scripts download the iOS 16.5 IPSW parts from Apple's CDN to your machine.
* **TrollStore** binaries: download them from the TrollStore project.
* Built kernels, images, logs and traces.

## Documentation

* [ARCHITECTURE](docs/ARCHITECTURE.md) — boot chain, memory map, how drivers are structured, how iOS user space is made to run
* [BUILD-AND-RUN](docs/BUILD-AND-RUN.md) — building, `xl`, the boot-arg conventions, safe-run rules, installed boot
* [SUBSYSTEMS](docs/SUBSYSTEMS.md) — per subsystem: how it works, flags, known issues, gotchas
* [DEBUGGING](docs/DEBUGGING.md) — logs, dumps, the bring-up method that was used, pitfalls

## Contributing

Issues and pull requests are welcome. If you change something:

* keep each change small and self-explanatory, one subject per commit;
* keep new drivers opt-in behind a boot-arg until they are proven;
* say in the commit message what you measured on the phone, not only what you changed;
* do not commit firmware, extracted vendor binaries, logs or dumps that identify a phone (serial numbers, MAC addresses).

## Licence

Original code and docs in `src/`, `scripts/`, `tools/` and `docs/` are under the [MIT licence](LICENSE). The kernel changes
modify XNU and are covered by the [Apple Public Source License 2.0](https://opensource.apple.com/apsl/), like upstream; files
with their own notices keep them ([NOTICE.md](NOTICE.md)). Third-party code and open licence questions are mapped in
[docs/LICENSES.md](docs/LICENSES.md); read it before making this repository public. This is an independent research
project, not affiliated with or endorsed by Apple Inc., Xiaomi or Qualcomm. iOS, iPhone and Apple are trademarks of Apple Inc.
