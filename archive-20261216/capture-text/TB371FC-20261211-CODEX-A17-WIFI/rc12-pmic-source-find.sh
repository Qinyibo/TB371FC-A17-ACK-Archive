#!/usr/bin/env bash
set -euo pipefail
find /var/tmp -maxdepth 5 \( -name 'tb371fc_pmic2_pd.c' -o -name 'tb371fc_charge_report.c' -o -name '*pmic2*dt*' \) -print
grep -nE 'ADC5_USB_IN_[IV]|CHG_TEMP' /var/tmp/tb371fc-sync-1207-build/src/include/dt-bindings/iio/qcom,spmi-vadc.h
grep -nE 'tcpm|charger|vbus' /var/tmp/tb371fc-sync-1207-build/out/.config | head -n 12