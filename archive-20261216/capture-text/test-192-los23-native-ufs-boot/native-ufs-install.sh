#!/system/bin/sh
# Run only in this tablet's independently verified original TWRP.
set -eu
set -o pipefail

super=/dev/block/by-name/super
meta=e997550814fc5ecca347a97930d953152a8fa97d8b050411166044008c66c4df
recovery=2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7
base=/tmp/tb371fc-192
mode=$1
expected_boot=$2

range_sha() {
    result=$(dd if="$1" bs=1048576 skip="$2" count="$3" iflag=skip_bytes,count_bytes status=none | sha256sum)
    printf '%s\n' "${result%% *}"
}

need() {
    if [ "$1" != "$2" ]; then
        echo "FAIL $3: actual=$1 expected=$2" >&2
        exit 1
    fi
}

verify_recovery() {
    need "$(id -u)" 0 root
    need "$(getprop ro.twrp.version)" 3.7.1_12-0 recovery-version
    need "$(getprop ro.boot.serialno)" TB371FC-UNIT-A serial
    need "$(getprop ro.boot.slot_suffix)" _a slot
    need "$(cat /proc/sys/kernel/random/boot_id)" "$expected_boot" recovery-boot-id
    test "$(cat /sys/class/power_supply/battery/voltage_now)" -ge 3700000
    need "$(readlink /proc/1/ns/mnt)" "$(readlink /proc/self/ns/mnt)" mount-namespace
    need "$(awk '$2=="/tmp" {print $3}' /proc/mounts)" tmpfs scratch-filesystem
    need "$(range_sha /dev/block/by-name/recovery_a 0 104857600)" "$recovery" original-recovery
    need "$(blockdev --getsize64 "$super")" 12884901888 super-capacity
    need "$(range_sha "$super" 0 2097152)" "$meta" super-metadata
}

partition() {
    name=$1
    case "$name" in
        system_a)
            capacity=9932111872
            bytes=1735544832
            offset=33554432
            original=a1175c0bf04914e47a8d5e447777d1248b0e7bf390b8a81d86343bf9705c72c2
            image=$base/system.img
            image_sha=688c8152d360d0895142d538e83107a4445abfefacc57ef1df8eff0ecddfa4c9
            ;;
        vendor_a)
            capacity=899739648
            bytes=541409280
            offset=11978932224
            original=69d0d33d3b2fc9fe95674693f4d5f51140fcb51e0ca4072018d8e7600ad32a65
            image=$base/vendor.img
            image_sha=f0aa7f96c915b6d01731d05f4722cba157a06dbbb1970550b9fb24b7b1886c76
            ;;
        *) exit 2 ;;
    esac
    mapped=$(readlink -f "/dev/block/mapper/$name")
    sys="/sys/class/block/${mapped##*/}"
    test -b "$mapped"
    need "$(cat "$sys/dm/name")" "$name" mapper-name
    need "$(blockdev --getsize64 "$mapped")" "$capacity" mapper-capacity
    need "$(blockdev --getro "$mapped")" 0 mapper-readonly
    need "$(ls -A "$sys/holders")" "" mapper-holders
    need "$(ls "$sys/slaves")" "$(basename "$(readlink -f "$super")")" mapper-backing
    mm=$(cat "$sys/dev")
    need "$(awk -v mm="$mm" '$3==mm {print}' /proc/self/mountinfo)" "" mapper-mounts
}

verify_input() {
    partition "$1"
    length=$bytes
    if [ "$name" = vendor_a ]; then
        length=$capacity
    fi
    need "$(wc -c < "$image" | tr -d ' ')" "$bytes" "$name-candidate-size"
    need "$(range_sha "$image" 0 "$bytes")" "$image_sha" "$name-candidate-sha"
    need "$(range_sha "$mapped" 0 "$length")" "$original" "$name-original"
    need "$(range_sha "$super" "$offset" "$length")" "$original" "$name-original-extent"
    echo "READY $name target=$mapped bytes=$bytes sha256=$image_sha"
}

write_range() {
    echo "WRITE_START $name target=$mapped bytes=$bytes"
    dd if="$image" of="$mapped" bs=1048576 count="$bytes" iflag=count_bytes conv=notrunc,fsync
    need "$(range_sha "$mapped" 0 "$bytes")" "$image_sha" "$name-readback"
    # The mapper and its backing device have separate block-device caches.
    # Drop the backing cache before verifying data written through the mapper.
    blockdev --flushbufs "$super"
    need "$(range_sha "$super" "$offset" "$bytes")" "$image_sha" "$name-extent-readback"
    need "$(range_sha "$super" 0 2097152)" "$meta" super-metadata
    echo "PASS $name bytes=$bytes sha256=$image_sha"
}

verify_recovery
case "$mode" in
    preflight)
        verify_input system_a
        verify_input vendor_a
        ;;
    install-system|install-vendor)
        verify_input "${mode#install-}_a"
        write_range
        ;;
    restore-system|restore-vendor)
        partition "${mode#restore-}_a"
        image="$base/$name.original.raw"
        image_sha=$original
        if [ "$name" = vendor_a ]; then
            bytes=$capacity
        fi
        need "$(wc -c < "$image" | tr -d ' ')" "$bytes" "$name-rollback-size"
        need "$(range_sha "$image" 0 "$bytes")" "$image_sha" "$name-rollback-sha"
        write_range
        ;;
    *) exit 2 ;;
esac
