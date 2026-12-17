#!/bin/bash
set -e
src=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
out=/mnt/d/capture/_extract-agent-e-src
echo "======= dpu_plane get_scanout / helper_funcs ======="
grep -n -E "get_scanout_buffer|drm_plane_helper_funcs|dpu_plane_helper|helper_private" \
  "$src/drivers/gpu/drm/msm/disp/dpu1/dpu_plane.c" \
  "$src/drivers/gpu/drm/msm/disp/dpu1/dpu_plane.h" \
  "$src/drivers/gpu/drm/msm/disp/mdp5/mdp5_plane.c" \
  "$src/drivers/gpu/drm/msm/disp/mdp4/mdp4_plane.c" \
  "$src/drivers/gpu/drm/msm/msm_atomic.c" \
  "$src/drivers/gpu/drm/msm/msm_fb.c" 2>/dev/null | tee "$out/msm-scanout-hits.txt"
echo "======= dpu_plane_helper_funcs struct dump ======="
# print the helper funcs structure
python3 - <<'PY'
from pathlib import Path
p=Path("/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a/drivers/gpu/drm/msm/disp/dpu1/dpu_plane.c")
lines=p.read_text(errors="replace").splitlines()
for i,l in enumerate(lines):
    if "drm_plane_helper_funcs" in l or "get_scanout" in l:
        s=max(0,i-5); e=min(len(lines), i+40)
        print(f"----- {p.name}:{i+1} -----")
        for j in range(s,e):
            print(f"{j+1}|{lines[j]}")
        print()
PY
echo "======= drm_fb_dma_get_scanout_buffer function ======="
sed -n '150,200p' "$src/drivers/gpu/drm/drm_fb_dma_helper.c"
echo "======= vtables get_scanout_buffer comment ======="
sed -n '1440,1520p' "$src/include/drm/drm_modeset_helper_vtables.h"
echo "======= drm_panic.c intro comments ======="
sed -n '1,80p' "$src/drivers/gpu/drm/drm_panic.c"