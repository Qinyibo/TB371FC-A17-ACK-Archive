#!/bin/bash
set -euo pipefail
SRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
echo '--- ACK drivers/input/misc ---'
ls "$SRC/drivers/input/misc" | grep -iE 'hap|vib|qti|qpnp|pm8' || true
echo '--- ACK Kconfig input misc haptic/vib ---'
grep -n -E 'HAPTIC|VIBRATOR|QTI_HAP|QPNP_HAP' "$SRC/drivers/input/misc/Kconfig" || true
echo '--- find qti-haptics.c anywhere under /var/tmp and /root (depth limited) ---'
for d in /var/tmp/ack-61865-build /root/ms /root/k0 /root; do
  if [ -d "$d" ]; then
    echo "SCAN $d"
    find "$d" -iname 'qti-haptics.c' -o -iname 'qpnp-haptics.c' -o -iname '*qti*hap*' 2>/dev/null | head -20
  fi
done
echo '--- tb371fc dts in ACK ---'
find "$SRC/arch" -iname '*tb371fc*' 2>/dev/null | head -40
