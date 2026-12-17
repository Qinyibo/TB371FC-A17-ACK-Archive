#!/bin/bash
set -eu
echo 'top of /root/ms/src'
ls /root/ms/src | head -30
echo '--- direct tests ---'
test -f /root/ms/src/drivers/input/misc/qti-haptics.c && echo FOUND /root/ms/src/drivers/input/misc/qti-haptics.c || echo MISS ms-src-direct
test -f /root/k0/drivers/input/misc/qti-haptics.c && echo FOUND /root/k0/drivers/input/misc/qti-haptics.c || echo MISS k0-direct
echo '--- find depth 4 names ---'
find /root/ms/src -maxdepth 4 -type d -name 'input' 2>/dev/null
find /root/k0 -maxdepth 4 -type d -name 'misc' 2>/dev/null | head
echo '--- ACK tb371fc dts ---'
SRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
find "$SRC/arch/arm64" -iname '*tb371fc*' 2>/dev/null
echo '--- ACK pmic@0 pon@800 ---'
grep -R -l --include='*.dts' --include='*.dtsi' 'pon@800' "$SRC/arch/arm64" 2>/dev/null | head
