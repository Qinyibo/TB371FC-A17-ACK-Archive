#!/bin/bash
set -euo pipefail
SRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
echo "SRC exists: $(test -d "$SRC" && echo yes)"
echo "======= files matching haptic/vibrator ======="
find "$SRC" \( -iname '*haptic*' -o -iname '*vibra*' \) \( -name '*.c' -o -name '*.h' -o -name 'Kconfig*' -o -name 'Makefile' -o -name '*.dtsi' -o -name '*.dts' -o -name '*.yaml' \) 2>/dev/null | head -100
echo "======= grep compatible qcom,haptics in *.c ======="
grep -R -l --include='*.c' --include='*.h' 'qcom,haptics' "$SRC" 2>/dev/null | head -40
echo "======= Kconfig symbols ======="
grep -R -n --include='Kconfig*' 'INPUT_QTI_HAPTICS\|INPUT_QCOM_SPMI_HAPTICS\|QTI_HAPTICS\|qti-haptics' "$SRC/drivers/input" "$SRC/drivers/leds" 2>/dev/null | head -50
echo "======= dts/dtsi hap in arch/arm64 ======="
grep -R -l --include='*.dts' --include='*.dtsi' 'qcom,haptics\|qti-haptics' "$SRC/arch/arm64" "$SRC/arch/arm64/boot/dts" 2>/dev/null | head -40
echo "======= any tb371fc dts ======="
find "$SRC" -iname '*tb371fc*' \( -name '*.dts' -o -name '*.dtsi' \) 2>/dev/null | head -40
