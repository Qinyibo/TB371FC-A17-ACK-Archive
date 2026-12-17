#!/bin/bash
set -eu
F=/root/ms/src/drivers/input/misc/qti-haptics.c
K=/root/ms/src/drivers/input/misc/Kconfig
M=/root/ms/src/drivers/input/misc/Makefile
echo '=== git ==='
git -C /root/ms/src rev-parse HEAD
git -C /root/ms/src log -1 --oneline
git -C /root/ms/src ls-files --error-unmatch drivers/input/misc/qti-haptics.c
wc -l "$F"
echo '=== compatible / of_device / sysfs / name ==='
grep -n -E 'compatible|qcom,haptics|qti-haptics|MODULE_|sysfs|leds|vibrator|FF_RUMBLE|input_set_capability|dev_err|vdd' "$F" | head -80
echo '=== Kconfig INPUT_QTI_HAPTICS ==='
grep -n -A 20 'config INPUT_QTI_HAPTICS' "$K"
echo '=== Makefile ==='
grep -n 'qti-haptics' "$M"
