#!/bin/bash
set -eu
SRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
echo '=== yaml / txt bindings ==='
find "$SRC/Documentation/devicetree/bindings" -iname '*spmi*gpio*' -o -iname '*pmic*gpio*' | head
echo '=== grep gpios-disallowed or pm8150b-gpio ==='
grep -R -n --include='*.yaml' --include='*.txt' --include='*.c' 'gpios-disallowed\|qcom,pm8150b-gpio\|qcom,spmi-gpio' "$SRC/Documentation/devicetree/bindings/pinctrl" "$SRC/drivers/pinctrl" 2>/dev/null | head -40
echo '=== Kconfig PINCTRL_QCOM_SPMI ==='
grep -n 'SPMI_PMIC\|spmi-gpio\|pinctrl-spmi' "$SRC/drivers/pinctrl/qcom/Kconfig" "$SRC/drivers/pinctrl/qcom/Makefile" | head
