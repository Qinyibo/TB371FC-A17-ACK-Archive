#!/usr/bin/env bash
set -euo pipefail
k=/var/tmp/tb371fc-sync-1207-build
r=/mnt/d/TB371FC-Kernel-Evolution
d=/mnt/d/capture/TB371FC-20261211-CODEX-A17-WIFI
for s in "$k"/pm8150b-chg-mod/qcom_pm8150b_charger.c "$k"/probe-pm/drivers/power/supply/qcom_pm8150b_charger.c "$k"/extra-modules/tb371fc_smb1396_pps.c; do
    if [[ -f "$s" ]]; then
        sha256sum "$s"
        grep -nE 'pm8150b-usb|tcpm-source-psy|regmap_(update_bits|write)|power_supply_get_by_name|compatible|PD_PPS' "$s"
    fi
done
sha256sum "$k/out/arch/arm64/boot/Image.gz" "$k/modules/qcom_pm8150b_charger.ko"
find "$k" -maxdepth 4 \( -name '*.dtb' -o -name '*.dts' -o -name 'mkbootimg*' \) -print
sed -n '1,180p' "$k/src/arch/arm64/boot/dts/qcom/pm8150b.dtsi"