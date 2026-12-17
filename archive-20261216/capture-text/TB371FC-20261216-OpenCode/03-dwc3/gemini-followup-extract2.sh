#!/bin/bash
set -euo pipefail
SRC=/mnt/aosp17/tb371fc-p0-clock-1215/align01/clean/src/drivers/usb/dwc3/gadget.c
OUT=/mnt/d/capture/TB371FC-20261216-OpenCode/03-dwc3
sed -n '3040,3155p' "$SRC" > "$OUT/gadget_start_region.txt"
sed -n '4860,4965p' "$SRC" > "$OUT/gadget_bind_region.txt"
