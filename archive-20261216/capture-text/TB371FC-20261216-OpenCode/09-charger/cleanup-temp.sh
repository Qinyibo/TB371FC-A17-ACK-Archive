#!/bin/bash
set -euo pipefail
BASE=/mnt/aosp17/tb371fc-p0-clock-1215/night-1216-0237
for m in "$BASE"/chg02-open-1216d/mnt_* "$BASE/mnt-test-open1216"; do
  if mountpoint -q "$m" 2>/dev/null; then
    umount "$m"
  fi
done
for p in \
  "$BASE/chg02-open-1216" \
  "$BASE/chg02-open-1216b" \
  "$BASE/chg02-open-1216c" \
  "$BASE/chg02-open-1216d" \
  "$BASE/extract-test-open1216" \
  "$BASE/mnt-test-open1216" \
  "$BASE/test-control-orig.img" \
  "$BASE/test-control-orig.img.log" \
  "$BASE/test-ext-orig.img" \
  "$BASE/test-ext-orig.img.log"; do
  if [ -e "$p" ]; then
    rm -rf "$p"
  fi
done
echo CLEANED
