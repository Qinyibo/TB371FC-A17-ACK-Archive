#!/bin/bash
set -euo pipefail
d=$(mktemp -d); mkdir "$d/v" "$d/s"
trap 'umount "$d/s" "$d/v" 2>/dev/null || :' EXIT
base=/mnt/d/capture/test-186-ufs-recovery-audit
mount -t erofs -o ro,loop "$base/vendor.img" "$d/v"
mount -t erofs -o ro,loop "$base/system.img" "$d/s"
f="$d/v/etc/init/hw/init.target.rc"
sha256sum "$f"; getfattr -d -m- "$f"
sed -n '150,220p' "$f"
grep -nE 'import|usb.controller' "$f"
find "$d/s" -maxdepth 5 -iname '*tb371fc*' -o -iname '*usb*rc' | head -55
grep -rInE 'sys.usb.controller|tb371fc-diag/UDC' "$d/s/etc/init" "$d/s/system/etc/init" 2>/dev/null | grep -E 'tb371fc|setprop' | head -35 || :

