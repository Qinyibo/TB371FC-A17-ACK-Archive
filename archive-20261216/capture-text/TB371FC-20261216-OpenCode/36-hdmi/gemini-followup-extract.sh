#!/bin/bash
set -euo pipefail
SRC=/mnt/aosp17/tb371fc-p0-clock-1215/align01/clean/src/drivers/gpu/drm/msm/dp/dp_ctrl.c
OUT=/mnt/d/capture/TB371FC-20261216-OpenCode/36-hdmi
grep -nE 'msm_dp_ctrl_enable_mainlink_clocks|msm_dp_ctrl_on_link|msm_dp_ctrl_on_stream|msm_dp_ctrl_deinitialize_mainlink|msm_dp_ctrl_off\(|msm_dp_ctrl_link_retrain|stream_clks_on|link_clks_on' "$SRC" > "$OUT/gemini-followup-lines.txt"
sed -n '1740,1855p' "$SRC" > "$OUT/enable_mainlink_region.txt"
sed -n '2250,2345p' "$SRC" > "$OUT/on_link_region.txt"
sed -n '2440,2575p' "$SRC" > "$OUT/on_stream_region.txt"
sed -n '760,900p' "$SRC" > "$OUT/deinit_mainlink_region.txt"
cat "$OUT/gemini-followup-lines.txt"
