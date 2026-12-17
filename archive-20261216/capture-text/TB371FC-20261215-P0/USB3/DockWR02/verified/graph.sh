set -euo pipefail
export DR=/soc@0/usb@a6f8800/usb@a600000 DP=/soc@0/display-subsystem@ae00000/displayport-controller@ae90000 I19=/soc@0/geniqup@8c0000/i2c@894000 PS=/soc@0/geniqup@ac0000/i2c@a84000/redriver@28 QMP=/soc@0/phy@88e8000
cmp "$DT" "$WPK/checked/candidate/after/dtb"
cmp "$ROLE/sink-drd.dtsi" "$C/USB3/DockRole01/sink-drd.dtsi"
cat "$DPW/ss03.dts" "$ROLE/sink-drd.dtsi" >role.dts
cat role.dts "$DPW/aux-sbu.dtsi" >aux.dts
cat aux.dts "$DPW/displayport.dtsi" >dp.dts
for s in role aux dp;do
 dtc -I dts -O dtb -o "$s.dtb" "$s.dts" 2>"$s.warnings"
 sed -E "s/^[^:]+:[0-9.-]+: //;s/^$s.dtb: //" "$s.warnings"|LC_ALL=C sort >"$s.normalized"
 LC_ALL=C comm -13 "$DPW/base.normalized" "$s.normalized" >"$s.new"
 head -3 "$s.new"
 if test "$s" = role; then test ! -s "$s.new"; else diff -u <(sed -E "s/.dts:[0-9.-]+$/.dts/" "$DPW/$s.new") <(sed -E "s/.dts:[0-9.-]+$/.dts/" "$s.new"); fi
 sha256sum "$s.dtb"
done
cmp role.dtb "$ROLE/role.dtb"
python3 -B "$ROLE/role-proof.py"
ln -sf role.dtb base.dtb
DT="$ROLE/role.dtb" python3 -B "$DPW/check-dp.py"
for s in role aux dp;do
 test "$(fdtget -ts "$s.dtb" "$CN" power-role)" = sink
 test "$(fdtget -ts "$s.dtb" "$CN" data-role)" = dual
 test "$(fdtget -tx "$s.dtb" "$CN" sink-pdos)" = "601912c 2d12c 3c0fa c0dc213c"
 test "$(fdtget -ts "$s.dtb" "$DR" dr_mode)" = otg
 fdtget "$s.dtb" "$DR" usb-role-switch
 test "$(fdtget -tx "$s.dtb" "$CN/ports/port@0/endpoint" remote-endpoint)" = "$(fdtget -tx "$s.dtb" "$DR/ports/port@0/endpoint" phandle)"
 test "$(fdtget -tx "$s.dtb" "$DR/ports/port@0/endpoint" remote-endpoint)" = "$(fdtget -tx "$s.dtb" "$CN/ports/port@0/endpoint" phandle)"
done
echo GRAPH_PASS
