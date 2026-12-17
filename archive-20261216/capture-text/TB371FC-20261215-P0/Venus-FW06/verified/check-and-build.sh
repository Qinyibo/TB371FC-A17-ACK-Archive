set -euo pipefail
cd "$VF6"
live="$WPK/actual-after"
gate_script="$P/stock-elf-01/replay/aosp17/kernel/unified/check-vendor.py"
cmp "$U/check-vendor.py" "$gate_script"
(cd "$H"; sha256sum --strict -c "$U/host.sha256")
(cd "$KNEW/out"; sha256sum --strict -c "$U/config.sha256")
(cd "$KNEW"; sha256sum --strict -c "$U/symvers.sha256")
echo "635bb7b8f929d836ec41522f2df6f3ee5e0f852d9ac0f4890ef6285daf653af7  $C/vendor-usb01.img"|sha256sum --strict -c -
mkdir baseline modules output
mount -t erofs -o ro,loop,nosuid,nodev,noexec "$C/vendor-usb01.img" baseline
ln -s "$WPK/candidate/modules/boot" modules/boot
ln -s "$UG/modules/vendor" modules/vendor
bash "$Q/gate.sh" "$KNEW/out" modules/boot baseline/lib/modules "$WRE/wr01live.tsv" "$VF6/gate" --require-m3
grep -q '"matched_live_names": 119' gate/modules.json
test "$(wc -l <gate/check.tsv)" = 292
python3 -B "$gate_script" baseline "$VF6"
diff -qr baseline/etc/vintf "$live/vendor/etc/vintf"
bash "$U/check-c208-vintf.sh" "$live" "$KNEW/out/.config" >vintf.log 2>&1
tail -1 vintf.log
cp -a "$UG/vendor" vendor
cp "$UG/fsconfig" fsconfig
pack() {
 export SOURCE_DATE_EPOCH=1796963693
 "$H/mkfs.erofs" -T 1796963693 -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 --mount-point=/vendor --fs-config-file=fsconfig "$1" vendor >"$1.log"
}
pack control.img
cmp control.img "$C/vendor-usb01.img"
echo UG01-exact
python3 -B install-fw.py
pack vendor-fw06.img
test "$(stat -c %s vendor-fw06.img)" -le 580661248
pack verify.img
cmp verify.img vendor-fw06.img
"$H/fsck.erofs" --extract vendor-fw06.img
mount -t erofs -o loop,ro,nosuid,nodev,noexec vendor-fw06.img output
python3 -B verify-fw.py baseline output
python3 -B "$gate_script" output "$VF6"
diff -qr output/etc/vintf "$live/vendor/etc/vintf"
umount output
umount baseline
sha256sum control.img vendor-fw06.img
stat -c %s vendor-fw06.img
echo FW06_PASS
