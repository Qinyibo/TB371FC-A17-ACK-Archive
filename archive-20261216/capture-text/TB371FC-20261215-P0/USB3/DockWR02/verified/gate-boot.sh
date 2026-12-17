set -euo pipefail
cd "$D2"
export PATH="$KTOOLS"
test "$(tail -1 graph2.log)" = GRAPH_PASS
cmp "$WPK/checked/candidate/boot.img" "$WRE/boot-wr01.img"
cmp "$WPK/candidate/modules/boot/ath11k.ko" "$WR/first/ath11k.ko"
mkdir checked-vendor
mount -t erofs -o ro,loop,nodev,nosuid,noexec vendor-fw-role/vendor-dr01.img checked-vendor
for v in role dp; do
 mkdir -p "$v/modules/boot"
 d="$v/modules/boot"
 cp -a "$WPK/candidate/modules/boot/." "$d/"
 ln -s "$D2/checked-vendor/lib/modules" "$v/modules/vendor"
 if test "$v" = dp; then
  for m in fsa4480 typec_displayport;do cp "$DPW/dp-checked/modules/boot/$m.ko" "$d/";done
  cmp "$d/fsa4480.ko" "$DPW/pass2/fsa4480.ko"
  for f in modules.alias modules.dep modules.softdep modules.load;do
   grep -Ev 'fsa4480|typec_displayport' "$DPW/dp-checked/modules/boot/$f" >"$v/$f.base"
   cmp "$v/$f.base" "$d/$f"
   cp "$DPW/dp-checked/modules/boot/$f" "$d/$f"
  done
 fi
 bash "$Q/gate.sh" "$KNEW/out" "$d" "$D2/checked-vendor/lib/modules" "$WRE/wr01live.tsv" "$D2/$v/gate" --require-m3
 python3 -B "$Q/regression.py" "$KNEW/out/.config" "$v/gate/modules.tsv"
 grep -E '"(matched_live_names|board_bad_modules|board_mismatches|imports|trial_mismatches|live_only)"' "$v/gate/modules.json"
 echo "$v GATE_PASS"
done
umount checked-vendor
