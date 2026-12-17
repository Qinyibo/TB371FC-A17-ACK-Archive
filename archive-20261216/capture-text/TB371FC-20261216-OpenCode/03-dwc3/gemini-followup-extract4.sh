#!/bin/bash
set -euo pipefail
SRC=/mnt/aosp17/tb371fc-p0-clock-1215/align01/clean/src/drivers/usb/gadget/udc/core.c
OUT=/mnt/d/capture/TB371FC-20261216-OpenCode/03-dwc3
sed -n '1680,1725p' "$SRC" > "$OUT/udc-bind-tail.txt"
grep -n "usb_gadget_udc_stop_locked\|usb_gadget_udc_start_locked" "$SRC" > "$OUT/udc-stop-lines.txt"
sed -n '1570,1635p' "$SRC" > "$OUT/udc-stop-region.txt"
cat "$OUT/udc-stop-lines.txt"
