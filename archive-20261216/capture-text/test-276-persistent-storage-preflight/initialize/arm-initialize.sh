set -eu
test "$(id -u)" = 0
test "$(getprop ro.boot.serialno)" = TB371FC-UNIT-A
test "$(getprop ro.product.device)" = TB371FC
test "$(getprop ro.boot.slot_suffix)" = _a
test "$(readlink -f /dev/block/bootdevice/by-name/userdata)" = /dev/block/sda15
test "$(readlink -f /dev/block/bootdevice/by-name/metadata)" = /dev/block/sda11
test "$(cat /sys/class/block/sda15/size)" = 219082392
test "$(cat /sys/class/block/sda11/size)" = 32768
test "$(cat /sys/class/block/sda15/ro)" = 0
grep -qx PARTNAME=userdata /sys/class/block/sda15/uevent
grep -qx PARTNAME=metadata /sys/class/block/sda11/uevent
test ! -e /metadata/vold/tb371fc
number="$(cat /sys/class/block/sda15/dev)"
awk -v dev="$number" '$3 == dev || $5 == "/data" { blocked=1 } END { exit blocked }' /proc/self/mountinfo /proc/1/mountinfo
test -z "$(ls -A /sys/class/block/sda15/holders)"
test -z "$(ls -A /sys/class/block/sda11/holders)"
before="$(dd if=/dev/block/sda15 bs=4096 count=2 2>/dev/null | sha256sum)"
set -- $before
test "$1" = a246b5bcef4a545154b28b3ad07205c2e73cf1f2e02cc23c8bcf9e872df9d1ad
printf '%s\n' 'userdata device, mounted state and original 8192-byte header verified'
dd if=/dev/zero of=/dev/block/sda15 bs=4096 count=2
sync
observed="$(dd if=/dev/block/sda15 bs=4096 count=2 2>/dev/null | sha256sum)"
expected="$(dd if=/dev/zero bs=4096 count=2 2>/dev/null | sha256sum)"
test "$observed" = "$expected"
printf '%s\n' 'userdata 8192-byte format marker read back successfully'
