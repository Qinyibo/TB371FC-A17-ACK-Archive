#!/bin/bash
set -euo pipefail
d=$(mktemp -d /var/tmp/tb371fc-281-usb-audit.XXXXXX)
echo "$d"
mkdir "$d/vendor" "$d/system"
cleanup(){ umount "$d/system" 2>/dev/null || :; umount "$d/vendor" 2>/dev/null || :; }
trap cleanup EXIT
base=/mnt/d/capture/test-186-ufs-recovery-audit
sha256sum "$base"/{system,vendor}.img
mount -t erofs -o ro,loop "$base/vendor.img" "$d/vendor"
mount -t erofs -o ro,loop "$base/system.img" "$d/system"
find "$d/vendor/etc/init" -maxdepth 1 -iname '*usb*' -o -iname '*tb371fc*'
grep -rInE 'sys.usb.controller|ro.boot.usbcontroller|tb371fc-diag/UDC|sys.usb.ffs.ready' "$d/vendor/etc/init" "$d/system/system/etc/init" 2>/dev/null | grep -E 'tb371fc|init.usb|hw/init' | head -100
getfattr -d -m- "$d/vendor/etc/init" 2>/dev/null || :
for f in /var/tmp/tb371fc-fast-persistent.cVEs1j/init.combined; do grep -nE 'overlay|/chosen|bootconfig|linux,init' "$f"; done

