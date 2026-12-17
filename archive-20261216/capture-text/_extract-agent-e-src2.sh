#!/bin/bash
set -e
out=/mnt/d/capture/_extract-agent-e-src
mkdir -p "$out"
src=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
echo "======= kernel src ======="
ls -ld "$src"
echo "======= pstore/ramoops paths ======="
find "$src" \( -iname '*ramoops*' -o -iname '*pstore_ram*' -o -path '*/fs/pstore/*' -o -path '*/drivers/acpi/*pstore*' \) 2>/dev/null | tee "$out/pstore-files.txt"
echo "======= DRM_PANIC files ======="
find "$src" \( -iname '*drm_panic*' -o -iname '*panic_qr*' \) 2>/dev/null | tee "$out/drm-panic-files.txt"
echo "======= dt files tb371fc/kona/sm8250 ======="
find "$src/arch/arm64/boot/dts" \( -iname '*tb371fc*' -o -iname '*spinel*' -o -iname '*kona*' -o -iname '*sm8250*' \) 2>/dev/null | head -80 | tee "$out/dt-files.txt"
echo "DONE_SRC_LIST"