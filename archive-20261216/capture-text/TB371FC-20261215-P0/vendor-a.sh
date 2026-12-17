#!/sbin/sh
set -eu
set -o pipefail
test "$#" -eq 4
from_size=$1
from_sha=$2
to_size=$3
to_sha=$4
img=/tmp/rc01.raw
dev=/dev/block/mapper/vendor_a
test "$(id -u)" = 0
test "$(getprop ro.serialno)" = TB371FC-UNIT-A
test "$(getprop ro.boot.slot_suffix)" = _a
test "$(getprop ro.product.device | tr '[:upper:]' '[:lower:]')" = tb371fc
test "$(getprop ro.boot.verifiedbootstate)" = orange
test -n "$(getprop ro.twrp.version)"
test -b "$dev"
path=$(readlink -f "$dev")
test "$(cat "/sys/class/block/${path##*/}/dm/name")" = vendor_a
test "$(blockdev --getsize64 "$dev")" -eq 580661248
test "$(wc -c < "$img")" -eq "$to_size"
test "$to_size" -le 580661248
test "$from_size" -le 580661248
test "$to_size" -gt 0
test "$from_size" -gt 0
hash=$(sha256sum "$img")
test "${hash%% *}" = "$to_sha"
d=$(cat "/sys/class/block/${path##*/}/dev")
awk -v d="$d" '$3==d { print "Mounted target:",$5; mounted=1 } END { exit mounted }' /proc/self/mountinfo
previous=$(head -c "$from_size" "$dev" | sha256sum)
echo "vendor_a before: $previous"
test "${previous%% *}" = "$from_sha"
test "$(blockdev --getro "$dev")" -eq 0
dd if="$img" of="$dev" bs=1048576 conv=fsync
readback=$(head -c "$to_size" "$dev" | sha256sum)
echo "vendor_a readback bytes=$to_size sha256=$readback"
test "${readback%% *}" = "$to_sha"
