set -euo pipefail
cd "$WPK"
test "$(realpath "$UG/vendor-usb01.img")" != "$(realpath "$C/vendor-usb01.img")"
test "$(stat -c %s "$C/vendor-usb01.img")" = 109772800
test "$(stat -c %s "$C/boot-ss03.img")" = 31649792
printf '%s  %s\n' 635bb7b8f929d836ec41522f2df6f3ee5e0f852d9ac0f4890ef6285daf653af7 "$C/vendor-usb01.img" 36c35f0136ed6016b37cf6d306774806bf02ab232c8918e5984f7464953663bd "$C/boot-ss03.img" 8b9764993c71ea06d2af9ef87feb073e994e682fbc7f1b19046e7a625dfe3532 "$WR/first/ath11k.ko" 07566e38e918113a06f05e7eba9c87d061eb88206dd6288c8899e36b51bd9efc "$WR/recovery.patch" |sha256sum --strict -c
(cd "$H";sha256sum -c --strict "$U/host.sha256")
(cd "$KNEW/out";sha256sum --strict -c "$U/config.sha256")
(cd "$KNEW";sha256sum --strict -c "$U/symvers.sha256")
test ! -s "$WR/first/abi.diff"
cmp "$U/check-vendor.py" "$P/stock-elf-01/replay/aosp17/kernel/unified/check-vendor.py"
cmp "$U/vendor.list" "$P/stock-elf-01/replay/aosp17/kernel/unified/vendor.list"
cmp "$UG/modules/boot/modules.load" "$P/stock-elf-01/replay/aosp17/kernel/unified/boot.load"
"$H/fsck.erofs" "$C/vendor-usb01.img"
mkdir vendor
mount -t erofs -o ro,loop,nosuid,nodev,noexec "$C/vendor-usb01.img" vendor
trap 'umount "$WPK/vendor"' EXIT
for level in control candidate; do
 mkdir -p "$level/modules/boot"
 cp -a "$UG/modules/boot/." "$level/modules/boot/"
 ln -s "$WPK/vendor/lib/modules" "$level/modules/vendor"
 if test "$level" = candidate;then
   llvm-strip --strip-debug -o "$level/modules/boot/ath11k.ko" "$WR/first/upper/out/drivers/net/wireless/ath/ath11k/ath11k.ko"
   cmp "$level/modules/boot/ath11k.ko" "$WR/first/ath11k.ko"
 fi
 bash "$Q/gate.sh" "$KNEW/out" "$level/modules/boot" "$WPK/vendor/lib/modules" "$C/ss03live.tsv" "$level/gate" --require-m3
 python3 -B "$P/stock-elf-01/replay/aosp17/kernel/unified/check-vendor.py" "$WPK/vendor" "$WPK/$level"
done
python3 -B "$Q/regression.py" "$KNEW/out/.config" candidate/gate/modules.tsv
bash "$U/check-c208-vintf.sh" "$SS3/live" "$KNEW/out/.config" >live-vintf.log 2>&1
tail -1 live-vintf.log
bash "$U/check-c208-vintf.sh" "$UG/actual" "$KNEW/out/.config" >compat.log 2>&1
tail -1 compat.log
echo "ALL_PRECHECKS_PASSED"
