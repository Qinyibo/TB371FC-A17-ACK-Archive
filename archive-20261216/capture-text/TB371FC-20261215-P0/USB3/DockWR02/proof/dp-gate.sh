set -euo pipefail
cd "$GD"
mkdir dp-gate
cd dp-gate
mkdir vendor modules
mount -t erofs -o ro,loop,nodev,nosuid,noexec ../ug03/vendor-ug03.img vendor
ln -s "$D2/dp/modules/boot" modules/boot
ln -s "$PWD/vendor/lib/modules" modules/vendor
bash "$Q/gate.sh" "$KNEW/out" modules/boot vendor/lib/modules "$DE2/role-ids.tsv" "$PWD/gate" --require-m3
diff -u "$D2/dp/gate/modules.tsv" gate/modules.tsv
grep -E '"(matched_live_names|board_bad_modules|board_mismatches|imports|trial_mismatches|live_only)"' gate/modules.json
diff -qr vendor/etc/vintf "$WPK/actual-after/vendor/etc/vintf"
bash "$U/check-c208-vintf.sh" "$WPK/actual-after" "$KNEW/out/.config" >vintf.log 2>&1
tail -1 vintf.log
cmp "$D2/boot-dp.img" "$DE2/boot-dp.img"
cmp "$D2/dp-extract/dtb" "$D2/dp.dtb"
umount vendor
echo DP_UG03_GATES_OK
