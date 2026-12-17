#!/system/bin/sh
set -eu
set -o pipefail

mode=$1
boot_id=$2
overall_next=$3
target_name=vendor_a
super=/dev/block/by-name/super
target=$(readlink -f "/dev/block/mapper/$target_name")
sys=/sys/class/block/${target##*/}
meta=e997550814fc5ecca347a97930d953152a8fa97d8b050411166044008c66c4df
original=b08b1c213f00078be587f28bfeed298f2db80f1e36f463d266d28f38d25cd016
diag=860d4db8e35ab7a3ef587753916831ab6b552e5a9bf04e07248265d699d5858d
backup_recovery=2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7
capacity=899739648
physical_offset=11978932224
base=/tmp/tb371fc-219
prefix=537174016

range_sha() {
    result=$(dd if="$1" bs=1048576 skip="$2" count="$3" iflag=skip_bytes,count_bytes status=none | sha256sum)
    printf '%s\n' "${result%% *}"
}
need() {
    if [ "$1" != "$2" ]; then
        echo "STOP $3: actual=$1 expected=$2" >&2
        exit 1
    fi
}

need "$(id -u)" 0 root
need "$(getprop ro.twrp.version)" 3.7.1_12-0 twrp
need "$(getprop ro.boot.serialno)" TB371FC-UNIT-A serial
need "$(getprop ro.boot.slot_suffix)" _a slot
need "$(cat /proc/sys/kernel/random/boot_id)" "$boot_id" reboot_guard
test "$(cat /sys/class/power_supply/battery/voltage_now)" -ge 3700000
need "$(readlink /proc/self/ns/mnt)" "$(readlink /proc/1/ns/mnt)" namespace
need "$(awk '$2=="/tmp" {print $3}' /proc/mounts)" tmpfs temp_volume
need "$(range_sha /dev/block/by-name/recovery_a 0 104857600)" "$backup_recovery" recovery_backup
need "$(blockdev --getsize64 "$super")" 12884901888 super_capacity
need "$(range_sha "$super" 0 2097152)" "$meta" super_metadata
test -b "$target"
need "$(cat "$sys/dm/name")" "$target_name" mapper
need "$(blockdev --getsize64 "$target")" "$capacity" mapper_capacity
need "$(blockdev --getro "$target")" 0 mapper_readonly
need "$(ls -A "$sys/holders")" "" holders
need "$(ls "$sys/slaves")" "$(basename "$(readlink -f "$super")")" backing
mm=$(cat "$sys/dev")
need "$(awk -v mm="$mm" '$3==mm {print}' /proc/self/mountinfo)" "" mounts
need "$(sed -n '2p' /proc/swaps)" "" swaps

case "$mode" in
    install)
        image="$base/vendor-228.img"
        length=$prefix
        image_sha=$diag
        expected_before=$original
        expected_after=$overall_next
        ;;
    restore)
        image="$base/vendor-a-before.img"
        length=$capacity
        image_sha=$original
        expected_before=$overall_next
        expected_after=$original
        ;;
    *) exit 2 ;;
esac

test "${#overall_next}" -eq 64
need "$(wc -c < "$image" | tr -d ' ')" "$length" image_length
need "$(range_sha "$image" 0 "$length")" "$image_sha" staged_image
need "$(range_sha "$target" 0 "$capacity")" "$expected_before" before_mapper
need "$(range_sha "$super" "$physical_offset" "$capacity")" "$expected_before" before_physical
echo "WRITE_START $mode $target_name $length"
dd if="$image" of="$target" bs=1048576 count="$length" iflag=count_bytes conv=notrunc,fsync
need "$(range_sha "$target" 0 "$capacity")" "$expected_after" after_mapper
blockdev --flushbufs "$super"
need "$(range_sha "$super" "$physical_offset" "$capacity")" "$expected_after" after_physical
need "$(range_sha "$super" 0 2097152)" "$meta" final_super_metadata
echo "PASS $mode $target_name sha256=$expected_after"
