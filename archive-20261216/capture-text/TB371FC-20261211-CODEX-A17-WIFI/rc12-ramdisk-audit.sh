#!/usr/bin/env bash
set -euo pipefail
w=/var/tmp/tb371fc-rc12-power.zQUa4W
file "$w/ramdisk"
xxd -l 16 "$w/ramdisk"
find /var/tmp/bootunpack -maxdepth 2 -type f -printf '%s %p\n'
fdtget -l "$w/dtb" /soc@0/spmi@c440000
fdtget -l "$w/merged-index2.dtb" /soc@0/spmi@c440000
for f in /var/tmp/tb371fc-sync-1207-build/{NOT-FOR-FLASH-pack-v3,dt-preflight}/work/*patched.dts; do
    grep -nE 'pmic@2|typec@1500|smb1396@34|qcom,pm8150b-vbus-reg' "$f" | head -n 20
done