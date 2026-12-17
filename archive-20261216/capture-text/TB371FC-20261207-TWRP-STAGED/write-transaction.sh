#!/system/bin/sh
set -eu
set -o pipefail
base=/tmp/tb371fc-integration-v3
boot_id=e7ca86a8-de54-407a-800b-3c676888b9fc
sh "$base/recovery-preflight.sh" preflight "$boot_id"
sh "$base/recovery-preflight.sh" verify-files "$boot_id"
test ! -e "$base/write-state"
boot=/dev/block/sde11
dtbo=/dev/block/sde17
vendor="$(readlink -f /dev/block/mapper/vendor_a)"
meta_hash() { dd if=/dev/block/sda6 bs=4096 count=512 status=none | sha256sum | cut -d ' ' -f 1; }
meta="$(meta_hash)"
checked() { sha256sum "$1" | cut -d ' ' -f 1; }
b0=3278af4dcc977be389d333e3afdb142d5a2bb4a692f0498859ce75c7370d1e22
d0=c1000d95b0177df0f52b93a941352b42a6aaf6c8c64c2b4653778ac26cedd372
v0=b08b1c213f00078be587f28bfeed298f2db80f1e36f463d266d28f38d25cd016
b1=2ad3236b26ae326c9eb1913dd260ca4c67b56af4caa35213f58c614f9ec9f95e
d1=b376a4e8f1a8f81e99baa8bec74615e0b2bf1b7bfdecbcb360dcc763dc596056
v1=356598aefb97b676ae1627a3c72874f96668692be429b8981b8e5ae578651e9d
test "$(checked "$base/candidate/boot_a.img")" = "$b1"
test "$(checked "$base/candidate/dtbo_a.img")" = "$d1"
test "$(checked "$base/candidate/vendor_a.raw")" = "$v1"
test "$(checked "$base/rollback/boot_a.img")" = "$b0"
test "$(checked "$base/rollback/dtbo_a.img")" = "$d0"
test "$(checked "$base/rollback/vendor_a.raw")" = "$v0"
write_img() {
  src="$1"; node="$2"; wanted="$3"
  test "$(cat /proc/sys/kernel/random/boot_id)" = "$boot_id" || return 1
  test "$(readlink -f /dev/block/mapper/vendor_a)" = "$vendor" || return 1
  test "$(wc -c < "$src")" = "$(blockdev --getsize64 "$node")" || return 1
  dd if="$src" of="$node" bs=1048576 conv=notrunc,fsync || return 1
  test "$(checked "$node")" = "$wanted" || return 1
  echo "READBACK_OK $node $wanted"
}
unwind() {
  trap - EXIT
  set +e
  echo ROLLBACK_STARTED
  bad=0
  case "$(cat "$base/write-state")" in
    boot) write_img "$base/rollback/boot_a.img" "$boot" "$b0" || bad=1
          write_img "$base/rollback/dtbo_a.img" "$dtbo" "$d0" || bad=1
          write_img "$base/rollback/vendor_a.raw" "$vendor" "$v0" || bad=1 ;;
    dtbo) write_img "$base/rollback/dtbo_a.img" "$dtbo" "$d0" || bad=1
          write_img "$base/rollback/vendor_a.raw" "$vendor" "$v0" || bad=1 ;;
    vendor) write_img "$base/rollback/vendor_a.raw" "$vendor" "$v0" || bad=1 ;;
  esac
  test "$(meta_hash)" = "$meta" || bad=1
  if [ "$bad" = 0 ]; then echo ROLLBACK_OK; else echo ROLLBACK_UNVERIFIED; fi
  exit 1
}
echo vendor > "$base/write-state"
trap unwind EXIT
write_img "$base/candidate/vendor_a.raw" "$vendor" "$v1"
echo dtbo > "$base/write-state"
write_img "$base/candidate/dtbo_a.img" "$dtbo" "$d1"
echo boot > "$base/write-state"
write_img "$base/candidate/boot_a.img" "$boot" "$b1"
test "$(meta_hash)" = "$meta"
trap - EXIT
echo verified > "$base/write-state"
echo THREE_TARGETS_WRITE_AND_READBACK_OK
