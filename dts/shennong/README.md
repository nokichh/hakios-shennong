# Xiaomi 14 Pro (`shennong`)

Snapdragon 8 Gen 3 (`sm8650`), **iOS 27.2 (`24B119`, `xnu-12377.121.6`)** RAM-only bring-up package.

- Boot chain: Mu-Silicium UEFI (`0xA7100000`, `0x300000`, header v4, `PAYLOAD_BASE=0xC7800000`) → `loader.efi` (`MAX_MEM_SIZE=0x3C0000000ULL`, 13.0 GiB) → XNU.
- Features configured: `cpufreq-epss`, `ddr-rpmh`, `buttons-pmic`, `touch-synaptics`, `display-scan`, `gpu-a750`, `wifi-wcn7850`, `torch-pm8350c`, `haptic-hap525`, `adsp-sm8650`, `bluetooth-wcn7850`.
- Companion docs & launcher: <https://github.com/nokichh/hakios-shennong>.
