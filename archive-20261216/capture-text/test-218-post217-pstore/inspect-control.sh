#!/bin/bash
set -euo pipefail
base=/mnt/d/capture/test-213-ack-f2fs-ro
mk=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
w=$(mktemp -d /var/tmp/tb371fc-pstore-check.XXXXXX)
(cd "$base"; sha256sum -c SHA256SUMS)
python3 -B "$mk/unpack_bootimg.py" --boot_img "$base/test-213.img" --out "$w/base" >/dev/null
mkdir "$w/ramdisk"
(cd "$w/ramdisk"; gzip -dc "$w/base/ramdisk" | cpio --quiet -idm --no-absolute-filenames)
cd "$w/ramdisk"
grep -rl --exclude='*.ko' --exclude-dir=dev --exclude-dir=system --exclude-dir=vendor TB371FC_PSTORE_BEGIN bin sbin init 2>/dev/null || true
grep -n -C 4 TB371FC_PSTORE_BEGIN init || true
for p in /chosen /aliases /soc@0/geniqup@9c0000/serial@988000 /reserved-memory/ramoops@9e400000; do
  fdtget -p "$w/base/dtb" "$p"
done
fdtget -ts "$w/base/dtb" /soc@0/geniqup@9c0000/serial@988000 compatible
fdtget -tx "$w/base/dtb" /reserved-memory/ramoops@9e400000 console-size
printf '%s\n' "$w"
