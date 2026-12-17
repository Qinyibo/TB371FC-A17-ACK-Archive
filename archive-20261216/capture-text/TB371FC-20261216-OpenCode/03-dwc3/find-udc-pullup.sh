#!/bin/bash
SRC=/mnt/aosp17/tb371fc-p0-clock-1215/align01/clean/src/drivers/usb/gadget
OUT=/mnt/d/capture/TB371FC-20261216-OpenCode/03-dwc3
grep -Rns -E 'usb_gadget_connect\(|->pullup|gadget_stop\(|udc_bind_to_driver|driver->bind' "$SRC/udc/core.c" "$SRC/composite.c" "$SRC/configfs.c" 2>/dev/null | head -100 > "$OUT/udc-pullup-lines.txt"
cat "$OUT/udc-pullup-lines.txt"
