#!/bin/bash
set -euo pipefail
FSCK=/mnt/aosp17/aosp17-qpr2-work/out/host/linux-x86/bin/fsck.erofs
D=/mnt/aosp17/tb371fc-p0-clock-1215/night-1216-0237/extract-test-open1216
if [ -e "$D" ]; then echo exists >&2; exit 1; fi
mkdir -p "$D"
"$FSCK" --extract="$D" /mnt/aosp17/tb371fc-p0-clock-1215/night-1216-0237/pno/pno02/vendor-pno01.img
find "$D" -maxdepth 2 | head -20
ls -la "$D" | head -10
