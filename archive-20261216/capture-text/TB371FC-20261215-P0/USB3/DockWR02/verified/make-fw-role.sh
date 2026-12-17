set -euo pipefail
cd "$D2"
hal=android.hardware.usb-service.tb371fc
export SOURCE_DATE_EPOCH=1796963693
echo "c606d80f713a9e5839a9763efaaab1f079d7f8175720f20e8cdf330e49b4bb49  $VF6/vendor-fw06.img" | sha256sum --strict -c -
echo "9f51da5dc36a653b4ab774df2747038a9ad51ce5cbdae1d5b6d3f173477114d6  $ROLE/drd/$hal" | sha256sum --strict -c -
(cd "$H";sha256sum --quiet --strict -c "$U/host.sha256")
(cd "$KNEW/out";sha256sum --strict -c "$U/config.sha256")
(cd "$KNEW";sha256sum --strict -c "$U/symvers.sha256")
mkdir vendor-fw-role
cd vendor-fw-role
mkdir baseline output
mount -t erofs -o ro,loop,nodev,nosuid,noexec "$VF6/vendor-fw06.img" baseline
cmp baseline/bin/hw/"$hal" "$ROLE/stock/$hal"
cmp "$VF6/reload/aosp17/kernel/unified/check-vendor.py" "$U/check-vendor.py"
ln -s "$VF6/modules" modules
bash "$Q/gate.sh" "$KNEW/out" modules/boot baseline/lib/modules "$WRE/wr01live.tsv" "$PWD/gate" --require-m3
cp -a "$VF6/vendor" vendor
cp "$VF6/fsconfig" fsconfig
pack() {
 "$H/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 --mount-point=/vendor --fs-config-file=fsconfig "$1" vendor >"$1.log"
}
pack control.img
cmp control.img "$VF6/vendor-fw06.img"
cat "$ROLE/drd/$hal" >"vendor/bin/hw/$hal"
pack vendor-dr01.img
test "$(stat -c %s vendor-dr01.img)" -le 580661248
pack repeat.img
cmp repeat.img vendor-dr01.img
"$H/fsck.erofs" --extract vendor-dr01.img
mount -t erofs -o ro,loop,nodev,nosuid,noexec vendor-dr01.img output
python3 -B ../verify-fw-role.py baseline output
python3 -B "$VF6/reload/aosp17/kernel/unified/check-vendor.py" output "$PWD"
diff -qr output/etc/vintf "$WPK/actual-after/vendor/etc/vintf"
bash "$U/check-c208-vintf.sh" "$WPK/actual-after" "$KNEW/out/.config" >vintf.log 2>&1
tail -1 vintf.log
llvm-readelf -l output/bin/hw/"$hal" |grep ' LOAD '
sha256sum control.img vendor-dr01.img
stat -c %s vendor-dr01.img
umount output
umount baseline
echo DR01_VENDOR_PASS
