#!/usr/bin/env bash
set -euo pipefail
k=/var/tmp/tb371fc-sync-1207-build
boot=/mnt/d/WSL/A17-RC11/boot_a_RC12.img
b=/mnt/aosp17/aosp17-qpr2-work/out/host/linux-x86/bin
w=$(mktemp -d /var/tmp/tb371fc-rc12-power.XXXXXX)
"$b/unpack_bootimg" --boot_img "$boot" --out "$w"
sha256sum "$boot" "$w"/{kernel,dtb,ramdisk} "$k/out/arch/arm64/boot/Image.gz"
printf 'inspection_dir=%s\n' "$w"
fdtget -l "$w/dtb" /soc@0/spmi@c440000/pmic@2
fdtget -tx "$w/dtb" /soc@0/spmi@c440000/pmic@2/adc@3100 phandle
fdtget -l "$w/dtb" /soc@0/spmi@c440000/pmic@2/adc@3100
modinfo "$k/modules/qcom_pm8150b_charger.ko" | grep -E 'filename|vermagic|alias|depends|srcversion'
sed -n '345,425p' "$k/pm8150b-chg-mod/qcom_pm8150b_charger.c"