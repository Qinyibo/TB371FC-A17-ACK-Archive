#!/bin/bash
SRC=/mnt/aosp17/tb371fc-p0-clock-1215/align01/clean/src
grep -Rns -E 'pm8941_pwrkey|pm8941-pwrkey|pm8941.*pwrkey|pwrkey_irq' \
  "$SRC/drivers/input" "$SRC/drivers/power" "$SRC/drivers/mfd" "$SRC/drivers/soc/qcom" 2>/dev/null | head -80
