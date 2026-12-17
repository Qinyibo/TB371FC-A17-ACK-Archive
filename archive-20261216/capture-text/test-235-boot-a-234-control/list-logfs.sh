#!/bin/bash
set -euo pipefail
src=/mnt/d/capture/test-235-boot-a-234-control/logfs-after-235.img
w=$(mktemp -d)
trap 'if mountpoint -q "$w"; then umount "$w"; fi; rmdir "$w"' EXIT
mount -t vfat -o ro,loop "$src" "$w"
findmnt -n -o FSTYPE,OPTIONS --target "$w"
TZ=Asia/Shanghai find "$w" -maxdepth 2 -mindepth 1 -printf '%P %y %s %TY-%Tm-%Td %TH:%TM:%TS\n' | sort
