#!/usr/bin/env bash
set -euo pipefail

TOP="/root/work/darwin27/hakios"
IOS="/root/work/darwin27/ios27"
IMG="${IMG:-$IOS/system27-prune-bt2.apfs}"
WIN_IMG="/mnt/d/hakios-work/system27-prune-bt2.apfs"
if [ ! -f "$IMG" ]; then
  IMG="$IOS/system27-prune-bt.apfs"
  WIN_IMG="/mnt/d/hakios-work/system27-prune-bt.apfs"
fi
FW_TAR="${FW_TAR:-$IOS/fw-shennong-v4.tar}"
if [ ! -f "$FW_TAR" ]; then
  FW_TAR="$IOS/fw-shennong-v2.tar"
fi

export BENCH_BOARD=shennong
export HAKIOS_BOARD=shennong
export BENCH_SECS="${BENCH_SECS:-3600}"
export BENCH_KERNEL="${BENCH_KERNEL:-/root/work/darwin27/xnu-12377-hakios/BUILD/obj/DEVELOPMENT_ARM64_BCM2837/mach.development.bcm2837}"
export BENCH_RAMDISK="${BENCH_RAMDISK:-$IOS/root26-darwin.apfs}"

cd "$TOP"
[ -f "$BENCH_KERNEL" ] || { echo "Missing kernel: $BENCH_KERNEL" >&2; exit 1; }
[ -f "$BENCH_RAMDISK" ] || { echo "Missing ramdisk: $BENCH_RAMDISK" >&2; exit 1; }
[ -f "$TOP/resident.img" ] || { echo "Missing resident.img" >&2; exit 1; }

if [ -d "/mnt/d/hakios-work" ] && [ -f "$IMG" ]; then
  if [ ! -f "$WIN_IMG" ] || [ "$IMG" -nt "$WIN_IMG" ]; then
    echo "Syncing $(basename "$IMG") to $WIN_IMG..."
    cp -f "$IMG" "$WIN_IMG.tmp" && mv -f "$WIN_IMG.tmp" "$WIN_IMG"
  fi
  IMG="$WIN_IMG"
fi

EXTRA_ARGS=""
if [ -f "$FW_TAR" ]; then
  IMG_SIZE=$(stat -c %s "$IMG")
  FW_OFF=$(printf '0x%x' "$IMG_SIZE")
  EXTRA_ARGS="fw_tar_off=$FW_OFF battmgr=1 adsp=1 adsp_step=11 adsp_keep=1 adsp_pause=500 sound=4 sound_rpc=0 bt=4 sensors=1 exec_deny=none"
fi

export BENCH_CMDLINE="${BENCH_CMDLINE:-vm_compression_limit=131072 island=2868 metal_m2v=1 fb_panel_hz=120 fb_hz=120 gpu_ccu_flush=0 gpu_push_ms=4 gpu_track_flush=1 surf_unlock_flush=1 fb_queue=1 gpu_fair_ms=10 tu_debug=sysmem thermal=1 gov_no_turbo=1 gov_hint_pct=70 gov_th_trip=850 gov_th_floor_mhz=2000 sgpu_speed=10 sgpu_touch_max=6 sgpu_th_trip=820 torch=3 torch_ma=100 torch_max_s=60 haptic=4 haptic_mv=2000 bl_trace=1 $EXTRA_ARGS}"

echo "=== Ensure phone reaches real shennong fastboot (never reuse old xnuloader session) ==="
if timeout 5 fastboot getvar product 2>&1 | grep -q "product: shennong"; then
  echo "already in shennong fastboot"
elif adb devices 2>/dev/null | grep -q "fbe9d937[[:space:]]*device"; then
  echo "phone is in Android (fbe9d937): running adb reboot bootloader"
  adb -s fbe9d937 reboot bootloader
elif timeout 5 fastboot devices 2>&1 | grep -q "xnuloader"; then
  echo "phone is in xnuloader: running fastboot reboot bootloader"
  timeout 10 fastboot reboot bootloader || true
fi

ready=0
for i in $(seq 1 35); do
  if timeout 5 fastboot getvar product 2>&1 | grep -q "product: shennong"; then
    echo "shennong fastboot ready (attempt $i)"
    ready=1
    break
  fi
  if adb devices 2>/dev/null | grep -q "fbe9d937[[:space:]]*device"; then
    echo "phone booted into Android (attempt $i): running adb reboot bootloader"
    adb -s fbe9d937 reboot bootloader || true
  fi
  sleep 2
done
[ "$ready" -eq 1 ] || { echo "ERROR: phone did not reach shennong fastboot" >&2; exit 1; }

echo "=== Booting fresh resident.img (RAM-only) ==="
timeout 40 fastboot boot "$TOP/resident.img"
loader_ready=0
for i in $(seq 1 25); do
  if timeout 5 fastboot devices 2>&1 | grep -q "xnuloader"; then
    echo "xnuloader ready (attempt $i)"
    loader_ready=1
    break
  fi
  sleep 2
done
[ "$loader_ready" -eq 1 ] || { echo "ERROR: xnuloader did not enumerate" >&2; exit 1; }

echo "=== Staging $(basename "$IMG") (~4 GB, RAM-only) ==="
./bench ramdisk "$IMG"

if [ -f "$FW_TAR" ]; then
  echo "=== Appending $(basename "$FW_TAR") at offset $FW_OFF ==="
  timeout 30 fastboot oem ramdisk append 2>&1 | grep -q OKAY
  timeout 120 fastboot stage "$FW_TAR" 2>&1 | grep -q OKAY
fi

echo "=== Launching iOS 27.2 (BENCH_SECS=$BENCH_SECS, BENCH_CMDLINE=$BENCH_CMDLINE) ==="
exec ./bench run
