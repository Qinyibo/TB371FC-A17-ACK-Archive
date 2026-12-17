#!/bin/bash
set -eu
Y=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a/Documentation/devicetree/bindings/pinctrl/qcom,pmic-gpio.yaml
echo '--- reserved / disallowed / drive-strength ---'
grep -n -E 'reserved|disallowed|drive-strength|power-source|output-enable' "$Y"
echo '--- haptics binding? ---'
find /var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a/Documentation/devicetree/bindings -iname '*haptic*'
