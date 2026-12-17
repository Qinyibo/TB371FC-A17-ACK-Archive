#!/bin/bash
A=/mnt/aosp17/tb371fc-p0-clock-1215/night-1216-0237/pno/pno02/vendor-pno01.img
B=/mnt/aosp17/tb371fc-p0-clock-1215/night-1216-0237/test-ext-orig.img
cmp -l "$A" "$B" | head -30 || true
echo ===DIFFCOUNT
cmp -l "$A" "$B" | wc -l || true
echo ===ROOT
dump.erofs --ls --path=/ "$A" 2>&1 | head -24
echo ===ROOTB
dump.erofs --ls --path=/ "$B" 2>&1 | head -24
echo ===OVERLAY
dump.erofs --ls --path=/overlay "$A" 2>&1 | head -20
echo ===OVERLAYB
dump.erofs --ls --path=/overlay "$B" 2>&1 | head -20
