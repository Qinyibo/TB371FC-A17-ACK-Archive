#!/bin/bash
set -euo pipefail
probe=/var/tmp/tb371fc-pstore-check.LLcztU/base/dtb
echo '-- REBOOT MODES --'
dtc -q -I dtb -O dts "$probe" | grep -n -B 12 -A 13 -E 'mode-(bootloader|recovery)|nvmem-reboot-mode|syscon-reboot-mode'
echo '-- SOURCE --'
src=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
grep -R -n -E 'tb371fc\.pon-bootloader|mode-bootloader' "$src/drivers/power/reset" "$src/drivers/firmware/psci" "$src/drivers/mfd" "$src/kernel/reboot.c" "$src/arch/arm64/kernel" || true
