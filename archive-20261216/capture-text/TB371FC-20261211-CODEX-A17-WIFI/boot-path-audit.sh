#!/usr/bin/env bash
set -euo pipefail
b=/mnt/aosp17/aosp17-qpr2-work
w=/var/tmp/tb371fc-rc12-power.zQUa4W
fdtget -l "$w/dtb" /soc@0 | grep -E 'spmi|usb|smb'
dtc -q -I dtb -O dts -o "$w/board.dts" "$w/dtb"
grep -nE 'pmic@2|spmi@|qcom,pm8150b-typec|qcom,pm8150b-charger|adc@3100|usb_vbus' "$w/board.dts" | head -n 30
grep -nE 'HandlePowerctlMessage|bootloader|command == .recovery.|reboot_reason == .recovery.|failed to write' "$b/system/core/init/reboot.cpp" | tail -n 70