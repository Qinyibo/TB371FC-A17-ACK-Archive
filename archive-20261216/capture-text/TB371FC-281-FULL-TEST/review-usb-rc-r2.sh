#!/bin/bash
set -euo pipefail
a=/mnt/d/capture/TB371FC-281-FULL-TEST
d=$(mktemp -d); mkdir "$d"/{s,v}
trap 'umount "$d/s" "$d/v" 2>/dev/null || :' EXIT
mount -t erofs -o ro,loop "$a/system.img" "$d/s"
mount -t erofs -o ro,loop "$a/vendor.img" "$d/v"
r="$d/s/system/etc/init/init.tb371fc-test-adb.rc"
sha256sum "$r"; cat "$r"; getfattr -d -m- "$r" || :
grep -rInE 'tb371fc_usb_adb|ro.adb.secure' "$d/s/system/etc/init" "$d/v/etc/init" | grep -E 'init\.tb|resetprop' | head -24 || :
grep -nE 'sys.usb.config=adb|sys.usb.configfs=1|start adbd|g1/UDC' "$d/s/system/etc/init/hw/init.usb.configfs.rc" | head -18
find "$d/s" -iname adb_keys -o -iname adbkey -o -iname adbkey.pub | head -10

