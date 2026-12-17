#!/bin/bash
set -euo pipefail
d=$(mktemp -d)
trap 'umount "$d" 2>/dev/null || :' EXIT
mount -t erofs -o ro,loop /mnt/d/capture/test-186-ufs-recovery-audit/vendor.img "$d"
f="$d/etc/init/hw/init.qcom.usb.rc"
sed -n '20,155p' "$f"
grep -rInE 'setprop (sys|vendor)\.usb\.controller|a600000\.(usb|dwc3)|tb371fc-diag/' "$d/etc/init" "$d/build.prop" | grep -v '/UDC ' | head -75
ls -l "$f"
getfattr -d -m- "$f" || :

