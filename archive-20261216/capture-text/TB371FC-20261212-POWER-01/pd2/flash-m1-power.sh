#!/system/bin/sh
# TWRP only. Arguments: staged length/hash and required prior length/hash.
set -eu
set -o pipefail
test "$#" -eq 4
size=$1
sha=$2
oldsize=$3
oldsha=$4
img=/tmp/vendor-pwr.img
dev=/dev/block/mapper/vendor_a
test "$(id -u)" = 0
test "$(getprop ro.serialno)" = TB371FC-UNIT-A
test "$(getprop ro.boot.slot_suffix)" = _a
test "$(getprop ro.product.device | tr '[:upper:]' '[:lower:]')" = tb371fc
test "$(getprop ro.boot.verifiedbootstate)" = orange
test -n "$(getprop ro.twrp.version)"
test -b "$dev"
path=$(readlink -f "$dev")
sys="/sys/class/block/${path##*/}"
test "$(cat "$sys/dm/name")" = vendor_a
test "$(blockdev --getsize64 "$dev")" -eq 580661248
test "$(wc -c < "$img")" -eq "$size"
test "$size" -le 580661248
test "$size" -gt 0
new=$(sha256sum "$img")
test "${new%% *}" = "$sha"
d=$(cat "$sys/dev")
awk -v d="$d" '$3==d { print "Mounted target:",$5; mounted=1 } END { exit mounted }' /proc/self/mountinfo
prior=$(head -c "$oldsize" "$dev" | sha256sum)
test "${prior%% *}" = "$oldsha"
echo "vendor_a before: $prior"
bat=/sys/class/power_supply/bms
test "$(cat /sys/bus/i2c/devices/1-0055/name)" = mm8013c06
test "$(readlink -f "$bat")" = "$(readlink -f /sys/bus/i2c/devices/1-0055/power_supply/bms)"
soc=$(cat "$bat/capacity")
uv=$(cat "$bat/voltage_now")
echo "battery: $soc% $uv uV"
test "$soc" -ge 25
test "$uv" -ge 3650000
blockdev --setrw "$dev"
test "$(blockdev --getro "$dev")" -eq 0
dd if="$img" of="$dev" bs=1048576 conv=fsync
blockdev --flushbufs "$dev"
readback=$(head -c "$size" "$dev" | sha256sum)
echo "vendor_a readback: $readback bytes=$size"
test "${readback%% *}" = "$sha"

