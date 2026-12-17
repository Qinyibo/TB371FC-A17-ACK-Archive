#!/system/bin/sh
set -eu
set -o pipefail
name=system_a
original=/tmp/tb371fc-191/system_a.original-prefix.raw
size=1735544832
full_size=9932111872
digest=a1175c0bf04914e47a8d5e447777d1248b0e7bf390b8a81d86343bf9705c72c2
super=/dev/block/by-name/super
meta=e997550814fc5ecca347a97930d953152a8fa97d8b050411166044008c66c4df
node=$(readlink -f "/dev/block/mapper/$name")
sys="/sys/class/block/${node##*/}"
prefix_sha() {
    result=$(dd if="$1" bs=1048576 skip="${2:-0}" count="$size" iflag=skip_bytes,count_bytes status=none | sha256sum)
    printf '%s\n' "${result%% *}"
}
metadata_sha() {
    result=$(dd if="$super" bs=4096 count=512 status=none | sha256sum)
    printf '%s\n' "${result%% *}"
}
test "$(id -u)" = 0
test "$(getprop ro.twrp.version)" = 3.7.1_12-0
test "$(getprop ro.boot.serialno)" = TB371FC-UNIT-A
test "$(getprop ro.boot.slot_suffix)" = _a
test "$(cat /proc/sys/kernel/random/boot_id)" = 33984f74-06f8-4566-9296-c6dccea0c3e3
test "$(cat /sys/class/power_supply/battery/voltage_now)" -ge 3700000
test "$(readlink /proc/1/ns/mnt)" = "$(readlink /proc/self/ns/mnt)"
test "$(awk '$2=="/tmp" {print $3}' /proc/mounts)" = tmpfs
test -b "$node"
test "$(cat "$sys/dm/name")" = "$name"
test "$(blockdev --getsize64 "$node")" = "$full_size"
test "$(blockdev --getro "$node")" = 0
test -z "$(ls -A "$sys/holders")"
test "$(ls "$sys/slaves")" = "$(basename "$(readlink -f "$super")")"
mm=$(cat "$sys/dev")
test -z "$(awk -v mm="$mm" '$3==mm {print}' /proc/self/mountinfo)"
test -z "$(sed -n '2p' /proc/swaps)"
test "$(blockdev --getsize64 "$super")" = 12884901888
test "$(metadata_sha)" = "$meta"
test "$(wc -c < "$original")" -eq "$size"
test "$(prefix_sha "$original")" = "$digest"
test "$(prefix_sha "$super" 33554432)" = "$digest"
test "$(prefix_sha "$node")" = "$digest"
echo "PREFLIGHT name=$name target=$node prefix=$size capacity=$full_size SHA256=$digest"
dd if="$original" of="$node" bs=1048576 count="$size" iflag=count_bytes conv=notrunc,fsync
echo "WRITE_COMPLETED name=$name bytes=$size"
post=$(prefix_sha "$node")
test "$post" = "$digest"
test "$(metadata_sha)" = "$meta"
echo "PASS name=$name sha256=$post super-metadata=$meta"
