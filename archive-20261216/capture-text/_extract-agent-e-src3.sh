#!/bin/bash
set -e
out=/mnt/d/capture/_extract-agent-e-src
src=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a

echo "======= drm_panic.h / get_scanout_buffer ======="
grep -n -E "get_scanout_buffer|drm_panic|DRM_PANIC" "$src/include/drm/drm_panic.h" "$src/include/drm/drm_plane.h" "$src/include/drm/drm_modeset_helper_vtables.h" 2>/dev/null | head -80

echo "======= grep get_scanout_buffer / drm_panic in drm drivers ======="
grep -R -n -E "get_scanout_buffer|drm_panic_register|drm_panic_setup|CONFIG_DRM_PANIC" \
  "$src/drivers/gpu/drm" --include='*.c' --include='*.h' 2>/dev/null | head -250 | tee "$out/drm-panic-grep.txt"

echo "======= msm dpu plane files ======="
find "$src/drivers/gpu/drm/msm" -iname '*plane*' -o -iname '*dpu*kms*' -o -iname '*drm_panic*' 2>/dev/null | tee "$out/msm-plane-files.txt"

echo "======= sm8250.dtsi uart/serial@988000 ======="
grep -n -E "988000|serial@|uart@|debug-uart|stdout-path|ttyMSM" "$src/arch/arm64/boot/dts/qcom/sm8250.dtsi" | head -80 | tee "$out/sm8250-uart-hits.txt"

echo "======= Kconfig DRM_PANIC ======="
grep -n -A 20 -E "config DRM_PANIC" "$src/drivers/gpu/drm/Kconfig" | head -60

echo "======= pstore Kconfig RAM ======="
grep -n -A 8 -E "config PSTORE" "$src/fs/pstore/Kconfig" | head -80
echo DONE