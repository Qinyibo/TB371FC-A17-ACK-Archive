#!/bin/bash
set -euo pipefail
p=/var/tmp/tb371fc-fast-persistent.cVEs1j
d=$(mktemp -d)
cd "$d"
gzip -dc "$p/ramdisk.gz" | cpio --quiet -id --no-absolute-filenames bin/vendor-overlay.erofs
fsck.erofs --extract="$d/vendor" "$d/bin/vendor-overlay.erofs"
echo "$d"
grep -nEi 'usb|vendor-overlay|autoconfig|switch_root|android-init' "$p/init.combined"
grep -nEi 'usb|udc|ffs|gadget' "$d/vendor/bin/tb371fc-autoconfig.sh" "$d/vendor/etc/ueventd.rc" || :
find "$d/vendor" -maxdepth 4 -ls

