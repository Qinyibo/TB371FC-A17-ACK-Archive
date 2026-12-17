#!/system/bin/sh
set -eu
set -o pipefail
name=vendor_a
original=/tmp/tb371fc-191/vendor_a.original.raw
size=899739648
digest=69d0d33d3b2fc9fe95674693f4d5f51140fcb51e0ca4072018d8e7600ad32a65
super=/dev/block/by-name/super
meta=e997550814fc5ecca347a97930d953152a8fa97d8b050411166044008c66c4df
node=$(readlink -f "/dev/block/mapper/$name")
sys="/sys/class/block/${node##*/}"
checked_sha() {
    result=$(sha256sum "$1")
    printf '%s\n' "${result%% *}"
}
test "$(id -u)" = 0
test "$(getprop ro.twrp.version)" = 3.7.1_12-0
test "$(getprop ro.boot.serialno)" = TB371FC-UNIT-A
test "$(getprop ro.boot.slot_suffix)" = _a
test "$(cat /proc/sys/kernel/random/boot_id)" = 436872a7-b48b-4bbf-8e73-ea275aca9fa6
test "$(cat /sys/class/power_supply/battery/voltage_now)" -ge 3700000
test "$(readlink /proc/1/ns/mnt)" = "$(readlink /proc/self/ns/mnt)"
test "$(awk '$2=="/tmp" {print $3}' /proc/mounts)" = tmpfs
test -b "$node"
test "$(cat "$sys/dm/name")" = "$name"
test "$(blockdev --getsize64 "$node")" = "$size"
test "$(blockdev --getro "$node")" = 0
test -z "$(ls -A "$sys/holders")"
test "$(ls "$sys/slaves")" = "$(basename "$(readlink -f "$super")")"
mm=$(cat "$sys/dev")
test -z "$(awk -v mm="$mm" '$3==mm {print}' /proc/self/mountinfo)"
test -z "$(sed -n '2p' /proc/swaps)"
test "$(blockdev --getsize64 "$super")" = 12884901888
result=$(dd if="$super" bs=4096 count=512 status=none | sha256sum)
test "${result%% *}" = "$meta"
result=$(dd if="$super" bs=4096 skip=2924544 count=219663 status=none | sha256sum)
test "${result%% *}" = "$digest"
test "$(wc -c < "$original")" -eq "$size"
test "$(checked_sha "$original")" = "$digest"
test "$(checked_sha "$node")" = "$digest"
echo "PREFLIGHT name=$name target=$node size=$size SHA256=$digest"
dd if="$original" of="$node" bs=1048576 count="$size" iflag=count_bytes conv=notrunc,fsync
echo "WRITE_COMPLETED name=$name size=$size"
post=$(checked_sha "$node")
test "$post" = "$digest"
result=$(dd if="$super" bs=4096 count=512 status=none | sha256sum)
test "${result%% *}" = "$meta"
echo "PASS name=$name sha256=$post super-metadata=$meta"
