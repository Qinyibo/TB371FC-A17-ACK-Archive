set -eu
k=/var/tmp/tb371fc-sync-1207-build
cd "$k"
ls -ld .git .config Module.symvers arch/arm64/boot/Image*
git status --short
git rev-parse HEAD
cat include/config/kernel.release
grep -nE 'pm8150b-usb-observed|PowerSupplySetProperty|power_supply_get_by_name|tcpm-source-psy|current_max' drivers/power/supply/qcom_pm8150b_charger.c
find "$k" -type f -name '*pm8150b*charger.ko' -print
