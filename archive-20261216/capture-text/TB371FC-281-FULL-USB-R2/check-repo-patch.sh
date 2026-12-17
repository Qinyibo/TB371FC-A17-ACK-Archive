#!/bin/bash
set -euo pipefail
d=$(mktemp -d); mkdir "$d/m" "$d/t"
trap 'umount "$d/m" 2>/dev/null || :' EXIT
mount -t erofs -o ro,loop /mnt/d/capture/TB371FC-281-FULL-TEST/system.img "$d/m"
r=system/etc/init/init.tb371fc-test-adb.rc
patch=/mnt/d/capture/test-281-native-fast-persistent/dot-github-handoff/checkout/tools/ack-workflow/ufs-native-281/usb-r2/281-system-bind-udc.patch
mkdir -p "$d/t/system/etc/init"
cp "$d/m/$r" "$d/t/$r"
cd "$d/t"
git apply --check "$patch"
git apply "$patch"
grep -F 'write /config/usb_gadget/tb371fc-diag/UDC a600000.usb' "$r"
grep -F 'on property:sys.usb.ffs.ready=1 && property:ro.boot.tb371fc_usb_adb=1' "$r"

