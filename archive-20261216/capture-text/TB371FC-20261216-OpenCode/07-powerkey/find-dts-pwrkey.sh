#!/bin/bash
SRC=/mnt/aosp17/tb371fc-p0-clock-1215/align01/clean/src
grep -Rns -E 'pm8941-pwrkey|qcom,pm8941-pwrkey|pon@800|pon@[0-9a-f]+' \
  "$SRC/arch/arm64/boot/dts/qcom" 2>/dev/null | head -80
