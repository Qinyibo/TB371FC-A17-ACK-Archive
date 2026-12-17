#!/system/bin/sh
set -eu
set -o pipefail
img=/tmp/system-media32.raw
dev=/dev/block/mapper/system_a
to_size=1330266112
to_sha=c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf

test "$(id -u)" = 0
test "$(getprop ro.serialno)" = TB371FC-UNIT-A
test "$(getprop ro.boot.slot_suffix)" = _a
test "$(getprop ro.product.device | tr '[:upper:]' '[:lower:]')" = tb371fc
test "$(getprop ro.boot.verifiedbootstate)" = orange
test -n "$(getprop ro.twrp.version)"
test -b "$dev"

path=$(readlink -f "$dev")
test "$(cat "/sys/class/block/${path##*/}/dm/name")" = system_a
test "$(blockdev --getsize64 "$dev")" -eq "$to_size"
test "$(wc -c < "$img")" -eq "$to_size"
hash=$(sha256sum "$img")
test "${hash%% *}" = "$to_sha"

d=$(cat "/sys/class/block/${path##*/}/dev")
awk -v d="$d" '$3==d { print "Mounted target:",$5; mounted=1 } END { exit mounted }' /proc/self/mountinfo
test "$(blockdev --getro "$dev")" -eq 0

echo "system_a target=$dev dm=system_a size=$to_size staging_sha=$to_sha"
dd if="$img" of="$dev" bs=1048576 conv=fsync
sync
blockdev --flushbufs "$dev"
readback=$(head -c "$to_size" "$dev" | sha256sum)
echo "system_a readback bytes=$to_size sha256=$readback"
test "${readback%% *}" = "$to_sha"
echo "WRITE_OK"
