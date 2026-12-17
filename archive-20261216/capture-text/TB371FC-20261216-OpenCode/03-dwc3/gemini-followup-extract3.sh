#!/bin/bash
set -euo pipefail
SRC=/mnt/aosp17/tb371fc-p0-clock-1215/align01/clean/src/drivers/usb/gadget/udc/core.c
OUT=/mnt/d/capture/TB371FC-20261216-OpenCode/03-dwc3
sed -n '690,775p' "$SRC" > "$OUT/udc-connect-region.txt"
sed -n '1635,1685p' "$SRC" > "$OUT/udc-bind-region.txt"
