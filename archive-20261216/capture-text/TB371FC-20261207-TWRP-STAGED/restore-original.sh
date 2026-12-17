#!/system/bin/sh
set -eu
set -o pipefail
base=/tmp/tb371fc-integration-v3
id_at_start="$1"
sh "$base/rollback-preflight.sh" preflight "$id_at_start"
boot=/dev/block/sde11
dtbo=/dev/block/sde17
vendor="$(readlink -f /dev/block/mapper/vendor_a)"
hash() { sha256sum "$1" | cut -d ' ' -f 1; }
meta() { dd if=/dev/block/sda6 bs=4096 count=512 status=none | sha256sum | cut -d ' ' -f 1; }
start="$(meta)"
b=3278af4dcc977be389d333e3afdb142d5a2bb4a692f0498859ce75c7370d1e22
d=c1000d95b0177df0f52b93a941352b42a6aaf6c8c64c2b4653778ac26cedd372
v=b08b1c213f00078be587f28bfeed298f2db80f1e36f463d266d28f38d25cd016
test "$(hash "$base/rollback/boot_a.img")" = "$b"
test "$(hash "$base/rollback/dtbo_a.img")" = "$d"
test "$(hash "$base/rollback/vendor_a.raw")" = "$v"
rw() {
 test "$(cat /proc/sys/kernel/random/boot_id)" = "$id_at_start"
 test "$(readlink -f /dev/block/mapper/vendor_a)" = "$vendor"
 test "$(wc -c < "$1")" = "$(blockdev --getsize64 "$2")"
 dd if="$1" of="$2" bs=1048576 conv=notrunc,fsync
 test "$(hash "$2")" = "$3"
 echo "RESTORED_AND_VERIFIED $2"
}
rw "$base/rollback/vendor_a.raw" "$vendor" "$v"
rw "$base/rollback/dtbo_a.img" "$dtbo" "$d"
rw "$base/rollback/boot_a.img" "$boot" "$b"
test "$(meta)" = "$start"
echo ORIGINAL_THREE_PARTITIONS_RESTORED
