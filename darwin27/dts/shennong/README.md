# Xiaomi 14 Pro (`shennong`, SM8650) — HakiOS iOS 27.2 Device Package

Place this directory at `arch/arm64/boot/dts/shennong/` inside
[nokichh/hakios-xnu-kernel](https://github.com/nokichh/hakios-xnu-kernel) (branch `shennong-ios27`).

- Boot chain: Mu-Silicium UEFI (`fd-base = 0xa7100000`, `fd-size = 0x300000`, header v4) -> `xnuloader` (`loader.efi`) -> `xnu-12377.121.6`.
- Build loader with `LOADER_CFLAGS="-DMAX_MEM_SIZE=0x3C0000000ULL"` to unlock the full 13.0 GiB contiguous RAM window (`0x8c0000000 - 0xc00000000`).
- Boot kernel with `vm_compression_limit=131072` (2.0 GiB compressor pool) so `kmem_data_shared_range` is not starved in the 48 GiB KVA space.
- Configured features: `cpufreq-epss`, `ddr-rpmh`, `buttons-pmic`, `touch-synaptics`, `display-scan`, `gpu-a750`, `wifi-wcn7850`, `torch-pm8350c`, `haptic-hap525`, `adsp-sm8650`.
