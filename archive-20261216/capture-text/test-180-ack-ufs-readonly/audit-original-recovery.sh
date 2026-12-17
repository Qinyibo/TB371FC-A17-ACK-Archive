#!/bin/bash
set -euo pipefail
backup=/var/tmp/tb371fc-overnight-20261128/recovery-backup.img
test "$(sha256sum "$backup" | cut -d ' ' -f 1)" = 2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7
tmp=$(mktemp -d /var/tmp/tb371fc-fastbootd-check.XXXXXX)
python3 -B /var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg/unpack_bootimg.py --boot_img "$backup" --out "$tmp"
file "$tmp/ramdisk"
if gzip -t "$tmp/ramdisk" 2>/dev/null; then
    gzip -dc "$tmp/ramdisk" | cpio --quiet -it > "$tmp/ramdisk.files"
elif lz4 -t "$tmp/ramdisk" 2>/dev/null; then
    lz4 -dc "$tmp/ramdisk" | cpio --quiet -it > "$tmp/ramdisk.files"
else
    exit 3
fi
grep -Ei 'fastbootd|usb.*rc|init.*rc' "$tmp/ramdisk.files" || :
printf 'tree=%s\n' "$tmp"

