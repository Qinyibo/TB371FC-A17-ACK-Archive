#!/system/bin/sh
set -eu
set -o pipefail
test "$#" -eq 2
size=$1
sha=$2
img=/tmp/tb371fc-rc19h-aidlwifi.img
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
test "$(wc -c < "$img")" -eq "$size"
test "$size" -le 580661248
set -- $(sha256sum "$img")
test "$1" = "$sha"
if awk '$2=="/vendor" { seen=1 } END { exit !seen }' /proc/mounts; then
    umount /vendor
fi
d=$(cat "/sys/class/block/${path##*/}/dev")
awk -v d="$d" '$3==d { print "Mounted target:",$5; mounted=1 } END { exit mounted }' /proc/self/mountinfo
prior=$(head -c 561299456 "$dev" | sha256sum)
set -- $prior
test "$1" = 25fba0d5ea0813b6e35947583c7c49558debad3427e997836d3aea6ded5fa7b4
printf 'pre-write RC19h-linkfix sha=%s\n' "$1"
blockdev --setrw "$dev"
test "$(blockdev --getro "$dev")" -eq 0
dd if="$img" of="$dev" bs=1048576 conv=fsync
sync
readback=$(head -c "$size" "$dev" | sha256sum)
set -- $readback
printf 'vendor_a readback sha=%s bytes=%s\n' "$1" "$size"
test "$1" = "$sha"
