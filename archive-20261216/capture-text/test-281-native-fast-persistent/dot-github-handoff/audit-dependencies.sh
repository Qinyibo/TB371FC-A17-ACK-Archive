#!/bin/bash
set -euo pipefail
d=$(mktemp -d); mkdir "$d/v" "$d/s"
trap 'umount "$d/s" "$d/v" 2>/dev/null || :' EXIT
base=/mnt/d/capture/test-186-ufs-recovery-audit
mount -t erofs -o ro,loop "$base/vendor.img" "$d/v"
mount -t erofs -o ro,loop "$base/system.img" "$d/s"
find "$d" -iname '*adbkey*' -o -iname '*adb_keys*' -o -iname '*authorized_keys*' -o -iname '*.pk8' -o -iname '*.p12' | sed "s|$d/||"
grep -rInF 'init.target.rc' "$d/s/system/etc/init" "$d/v/etc/init" | head -10 || :
cat "$d/s/system/etc/init/init.tb371fc-test-adb.rc"
grep -rInE 'ro\.adb\.secure|service\.adb\.tcp\.port|persist\.adb\.tcp\.port' "$d/s/system/etc/init" "$d/v/etc/init" | head -15 || :

