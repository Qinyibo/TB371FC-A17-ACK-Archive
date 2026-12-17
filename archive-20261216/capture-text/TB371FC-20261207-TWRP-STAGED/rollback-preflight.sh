#!/system/bin/sh
set -eu
set -o pipefail
mode="$1"
expected_boot_id="$2"
base=/tmp/tb371fc-integration-v3
test "$(id -u)" = 0
test "$(getprop ro.twrp.version)" = 3.7.1_12-0
test "$(getprop ro.boot.serialno)" = TB371FC-UNIT-A
test "$(getprop ro.boot.slot_suffix)" = _a
test "$(cat /proc/sys/kernel/random/boot_id)" = "$expected_boot_id"
test "$(awk '$2=="/tmp" {print $3}' /proc/mounts)" = tmpfs
test "$(readlink /proc/1/ns/mnt)" = "$(readlink /proc/self/ns/mnt)"
test "$(cat /sys/class/power_supply/battery/voltage_now)" -ge 3700000
test -z "$(sed -n '2p' /proc/swaps)"
shaval() { sha256sum "$1" | cut -d ' ' -f 1; }
test "$(shaval /dev/block/by-name/recovery_a)" = 2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7
boot=$(readlink -f /dev/block/by-name/boot_a)
dtbo=$(readlink -f /dev/block/by-name/dtbo_a)
vendor=$(readlink -f /dev/block/mapper/vendor_a)
super=$(readlink -f /dev/block/by-name/super)
test "$boot" = /dev/block/sde11
test "$dtbo" = /dev/block/sde17
test "$super" = /dev/block/sda6
test "$boot" != "$dtbo"; test "$dtbo" != "$vendor"; test "$vendor" != "$boot"
v_sys="/sys/class/block/$(basename "$vendor")"
test "$(cat "$v_sys/dm/name")" = vendor_a
test "$(ls "$v_sys/slaves")" = sda6
test "$(blockdev --getsize64 "$super")" = 12884901888
for p in "$boot" "$dtbo" "$vendor"; do
 test -b "$p"
 test "$(blockdev --getro "$p")" = 0
 sys="/sys/class/block/$(basename "$p")"
 test -z "$(ls -A "$sys/holders")"
 mm=$(cat "$sys/dev")
 test -z "$(awk -v mm="$mm" '$3==mm {print}' /proc/self/mountinfo)"
done
test "$(blockdev --getsize64 "$boot")" = 100663296
test "$(blockdev --getsize64 "$dtbo")" = 25165824
test "$(blockdev --getsize64 "$vendor")" = 899739648
case "$mode" in
 preflight)
  test "$(shaval "$boot")" = 2ad3236b26ae326c9eb1913dd260ca4c67b56af4caa35213f58c614f9ec9f95e
  test "$(shaval "$dtbo")" = b376a4e8f1a8f81e99baa8bec74615e0b2bf1b7bfdecbcb360dcc763dc596056
  test "$(shaval "$vendor")" = 356598aefb97b676ae1627a3c72874f96668692be429b8981b8e5ae578651e9d
  echo TARGET_PREFLIGHT_OK
  ;;
 verify-files)
  for dir in candidate rollback; do (cd "$base/$dir"; sha256sum -c SHA256SUMS); done
  echo STAGING_VERIFIED
  ;;
 *) exit 42 ;;
esac
