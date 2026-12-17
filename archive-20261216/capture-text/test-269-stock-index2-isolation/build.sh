set -euo pipefail
cd /mnt/d/capture/test-269-stock-index2-isolation
old=../test-260-ack-dtb-only/stock-overlay-2.dtbo
new=entry-2.dtbo
dtc -q -I dts -O dtb -o "$new" entry-2.dts
for field in model compatible; do
    read -ra value <<< "$(fdtget -t s "$old" / "$field")"
    if [[ $field == model ]]; then
        fdtput -t s "$new" / "$field" "$(fdtget -t s "$old" / "$field")"
    else
        fdtput -t s "$new" / "$field" "${value[@]}"
    fi
    test "$(fdtget -t bx "$old" / "$field")" = "$(fdtget -t bx "$new" / "$field")"
done
fdtput -t x "$new" / qcom,board-id b 0
for base in ../test-268-stock-without-symbols/stock-no-symbols.dtb ../test-260-ack-dtb-only/ack-0.dtb; do
    name=$(basename "$base" .dtb)
    fdtoverlay -i "$base" -o "$name.merged.dtb" "$new"
    test "$(fdtget -t s "$name.merged.dtb" /chosen tb371fc,dtbo-control)" = entry-2
    fdtput -d "$name.merged.dtb" /chosen tb371fc,dtbo-control
    diff -u <(dtc -q -s -I dtb -O dts "$base") <(dtc -q -s -I dtb -O dts "$name.merged.dtb")
done
sha256sum "$new"
