#!/bin/bash
set -euo pipefail
echo '=== targeted dirs ==='
for d in \
  /root/ms/src \
  /root/k0 \
  /var/tmp/ack-61865-build/src \
  /var/tmp/ack-61865-build \
  /home
 do
  if [ -e "$d" ]; then echo "EXISTS $d"; else echo "MISS $d"; fi
 done
echo '=== find qti-haptics in likely trees (maxdepth 8) ==='
for d in /root/ms/src /root/k0 /var/tmp/ack-61865-build/src; do
  [ -d "$d" ] || continue
  echo "SCAN $d"
  find "$d" -maxdepth 8 \( -iname 'qti-haptics.c' -o -iname 'qpnp-haptics.c' -o -iname 'qcom-hv-haptics.c' -o -iname '*qti*haptic*' \) 2>/dev/null
 done
echo '=== ACK tb371fc dts ==='
SRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
find "$SRC/arch/arm64" -iname '*tb371fc*' 2>/dev/null
echo '=== ACK sm8250 dtsi hap? ==='
grep -l -R --include='*.dts' --include='*.dtsi' -E 'qcom,haptics|qti-haptics' "$SRC/arch/arm64/boot" 2>/dev/null | head
