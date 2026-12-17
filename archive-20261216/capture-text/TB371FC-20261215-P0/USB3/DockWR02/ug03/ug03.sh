set -euo pipefail
cd "$GD"
base="$D2/vendor-fw-role"
hal=android.hardware.usb.gadget-service.tb371fc
export SOURCE_DATE_EPOCH=1796963693
echo "ff9e8b0f9f4016729600113a949c7590a8cab59173318d091c0e3d955f6c2aa7  $base/vendor-dr01.img" | sha256sum --strict -c -
echo "e5017df0f5a2ab12729435fc27b3bda38a28db07af0412be679653b6fd2ba935  $GD/b2/$hal" | sha256sum --strict -c -
(cd "$H";sha256sum --quiet --strict -c "$U/host.sha256")
(cd "$KNEW/out";sha256sum --strict -c "$U/config.sha256")
(cd "$KNEW";sha256sum --strict -c "$U/symvers.sha256")
mkdir ug03
cd ug03
mkdir baseline output
mount -t erofs -o ro,loop,nodev,nosuid,noexec "$base/vendor-dr01.img" baseline
cmp baseline/bin/hw/"$hal" "$UG/build2/$hal"
cmp "$VF6/reload/aosp17/kernel/unified/check-vendor.py" "$U/check-vendor.py"
mkdir modules
ln -s "$D2/role/modules/boot" modules/boot
ln -s "$PWD/baseline/lib/modules" modules/vendor
bash "$Q/gate.sh" "$KNEW/out" modules/boot baseline/lib/modules "$DE2/role-ids.tsv" "$PWD/gate" --require-m3
cp -a "$base/vendor" vendor
cp "$base/fsconfig" fsconfig
pack() {
 "$H/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 --mount-point=/vendor --fs-config-file=fsconfig "$1" vendor >"$1.log"
}
pack control.img
cmp control.img "$base/vendor-dr01.img"
cat "$GD/b2/$hal" >"vendor/bin/hw/$hal"
pack vendor-ug03.img
test "$(stat -c %s vendor-ug03.img)" -le 580661248
pack repeat.img
cmp repeat.img vendor-ug03.img
"$H/fsck.erofs" --extract vendor-ug03.img
mount -t erofs -o ro,loop,nodev,nosuid,noexec vendor-ug03.img output
python3 -B ../verify-fw-role.py baseline output
python3 -B "$VF6/reload/aosp17/kernel/unified/check-vendor.py" output "$PWD"
diff -qr output/etc/vintf "$D2/role-live.Xtpd/vendor/etc/vintf"
bash "$U/check-c208-vintf.sh" "$D2/role-live.Xtpd" "$KNEW/out/.config" >vintf.log 2>&1
tail -1 vintf.log
llvm-readelf -l output/bin/hw/"$hal" |grep ' LOAD '
sha256sum control.img vendor-ug03.img
stat -c %s vendor-ug03.img
umount output
umount baseline
echo UG03_VENDOR_PASS
