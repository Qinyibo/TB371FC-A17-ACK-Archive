#!/bin/bash
set -euo pipefail
SRC=/mnt/aosp17/tb371fc-p0-clock-1215/align01/clean/src/drivers/gpu/drm/msm/dp/dp_ctrl.c
OUT=/mnt/d/capture/TB371FC-20261216-OpenCode/36-hdmi
sed -n '1955,2025p' "$SRC" > "$OUT/deinit_mainlink_region2.txt"
sed -n '2340,2410p' "$SRC" > "$OUT/on_link_tail.txt"
sed -n '2590,2665p' "$SRC" > "$OUT/ctrl_off_region.txt"
sed -n '2650,2710p' "$SRC" > "$OUT/off_link_stream_region.txt"
