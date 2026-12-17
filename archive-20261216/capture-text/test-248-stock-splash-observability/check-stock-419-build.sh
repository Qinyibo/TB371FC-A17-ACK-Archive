#!/usr/bin/env bash
set -euo pipefail
sed -n '84,148p' "/mnt/c/Users/<HOSTUSER>/.gemini/antigravity/scratch/TB371FC-ColorOS16/kernel-patches/usb-ps5169/build_kernel_53.sh"
ls -l /root/ms/out-ksu/arch/arm64/boot/Image /root/ms/out-ksu/Module.symvers /root/ms/out-ksu/.config
sha256sum /root/ms/out-ksu/arch/arm64/boot/Image /root/ms/out-ksu/Module.symvers
df -h /root/ms/out-ksu
