#!/usr/bin/env bash
set -euo pipefail
w=/var/tmp/tb371fc-rc12-power.zQUa4W
k=/var/tmp/tb371fc-sync-1207-build
gzip -dc "$w/ramdisk" | cpio -i --quiet --to-stdout bin/tb371fc-subsys/modules.load
modinfo "$k/modules/qcom_pm8150b_charger.ko" | head -n 15
grep -nE '^CONFIG_(MFD_SPMI_PMIC|QCOM_SPMI_ADC5|TYPEC_QCOM_PMIC|IIO|QCOM_SPMI_ADC_TM5|REGULATOR_QCOM_USB_VBUS)' "$k/out/.config"
fdtget -tx "$w/dtb" /soc@0/spmi@c440000 phandle
grep -nE 'rpmh-regulators-0|rpmh-regulators| = .*ldo2' "$w/board.dts" | tail -n 18