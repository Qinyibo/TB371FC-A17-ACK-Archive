#!/bin/bash
set -euo pipefail
here=/mnt/d/capture/dot-182-fastboot-stability
cd /root/tb371fc-v192-fullrom-20261128/kernelsu-images
exec > >(tee "$here/v192-exact-verification.log") 2>&1
trap 'r=$?; printf "exit=%s\n" "$r"; date -u +%FT%TZ; printf "%s\n" "$r" > "$here/v192-exact-verification.exit"' EXIT
date -u +%FT%TZ
cat <<'CHECK' | stdbuf -oL sha256sum -c -
81ac53e21ba52c106e5b487267bba97ebd68357138cd6de181ecef7f57930d39  product_a.img
69d0d33d3b2fc9fe95674693f4d5f51140fcb51e0ca4072018d8e7600ad32a65  vendor_a.img
feb870fa253a52ee51e24ec4ea80155722277abb6e5943f971588d96c97e0735  system_ext_a.img
257a138b48afb87e3cd46c19052d3e74901c85de0a1b086655d02ad86af522e7  system_a.img
CHECK
printf '%s\n' 'All four SHA-256 values match the 179 device readback.'
