set -euo pipefail
cd "$CG"
export SOURCE_DATE_EPOCH=1796963693
(cd "$H";sha256sum --strict -c "$U/host.sha256")
(cd "$KNEW/out";sha256sum --strict -c "$U/config.sha256")
(cd "$KNEW";sha256sum --strict -c "$U/symvers.sha256")
(cd "$VE6";sha256sum --strict -c --quiet FW06.sha256)
cmp "$VF6/reload/aosp17/kernel/unified/check-vendor.py" "$U/check-vendor.py"
grep -qx '/vendor/etc(/\.\*)? u:object_r:vendor_configs_file:s0' "$PF"
cmp "$VF6/vendor-fw06.img" "$VE6/vendor-fw06.img"
mkdir baseline output
mount -t erofs -o ro,loop,nodev,nosuid,noexec "$VE6/vendor-fw06.img" baseline
ln -s "$VF6/modules" modules
bash "$Q/gate.sh" "$KNEW/out" modules/boot baseline/lib/modules "$WRE/wr01live.tsv" "$CG/gate" --require-m3
test "$(wc -l <gate/check.tsv)" = 292
grep -q '"matched_live_names": 119' gate/modules.json
python3 -B "$VF6/reload/aosp17/kernel/unified/check-vendor.py" baseline "$CG"
diff -qr baseline/etc/vintf "$WPK/actual-after/vendor/etc/vintf"
bash "$U/check-c208-vintf.sh" "$WPK/actual-after" "$KNEW/out/.config" >vintf.log 2>&1
tail -1 vintf.log
cp -a "$VF6/vendor" vendor
cp "$VF6/fsconfig" fsconfig
pack() {
 "$H/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 --mount-point=/vendor --fs-config-file=fsconfig "$1" vendor >"$1.log"
}
pack control.img
cmp control.img "$VE6/vendor-fw06.img"
python3 -B assets.py install
pack vendor-chg01.img
test "$(stat -c %s vendor-chg01.img)" -le 580661248
pack repeat.img
cmp repeat.img vendor-chg01.img
"$H/fsck.erofs" --extract vendor-chg01.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec vendor-chg01.img output
python3 -B assets.py check
python3 -B "$VF6/reload/aosp17/kernel/unified/check-vendor.py" output "$CG"
diff -qr output/etc/vintf "$WPK/actual-after/vendor/etc/vintf"
umount output
umount baseline
sha256sum control.img vendor-chg01.img
stat -c %s vendor-chg01.img
echo PASS
