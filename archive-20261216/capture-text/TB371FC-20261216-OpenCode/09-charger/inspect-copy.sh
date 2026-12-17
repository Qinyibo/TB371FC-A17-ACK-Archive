#!/bin/bash
A=/mnt/aosp17/tb371fc-p0-clock-1215/night-1216-0237/pno/pno02/vendor
B=/mnt/aosp17/tb371fc-p0-clock-1215/night-1216-0237/chg02-open-1216c/vendor
diff -qr "$A" "$B" | head -20
echo diff_rc=${PIPESTATUS[0]}
echo ===DUP_A
find "$A" -printf '%i %y %p\n' | sort -n | awk 'seen[$1]++{print}'
echo ===DUP_B
find "$B" -printf '%i %y %p\n' | sort -n | awk 'seen[$1]++{print}'
echo ===LINK
find "$A" "$B" -type l -printf '%p -> %l\n' | head -30
echo ===DIRS_A
find "$A" -type d | wc -l
find "$B" -type d | wc -l
