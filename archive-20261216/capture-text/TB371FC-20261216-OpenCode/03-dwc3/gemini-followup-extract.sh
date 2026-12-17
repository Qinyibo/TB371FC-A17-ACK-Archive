#!/bin/bash
set -euo pipefail
SRC=/mnt/aosp17/tb371fc-p0-clock-1215/align01/clean/src/drivers/usb/dwc3
OUT=/mnt/d/capture/TB371FC-20261216-OpenCode/03-dwc3
sed -n '2740,2870p' "$SRC/gadget.c" > "$OUT/soft_connect_region.txt"
sed -n '2890,3050p' "$SRC/gadget.c" > "$OUT/start_region.txt"
grep -n "request_irq\|free_irq\|devm_request_threaded_irq\|dwc3_gadget_soft_connect\|__dwc3_gadget_start\|err1:\|err0:" "$SRC/gadget.c" | head -80 > "$OUT/irq-lines.txt"
cat "$OUT/irq-lines.txt"
