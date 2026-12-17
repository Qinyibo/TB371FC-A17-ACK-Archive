set -euo pipefail
cd /mnt/d/capture/test-270-ack-labelled-overlay
base=../test-260-ack-dtb-only/ack-0.dtb
cp -- "$base" ack-labelled.dtb
dtc -q -I dtb -O dts "$base" -o baseline.dts
phandle=$(python3 - <<'PY'
import re
from pathlib import Path
text = Path('baseline.dts').read_text()
handles = [int(x, 16) for x in re.findall(r'(?m)^\s*(?:linux,)?phandle = <0x([0-9a-f]+)>;', text)]
assert handles
print(f'{max(handles) + 1:x}')
PY
)
if fdtget -t x "$base" /chosen phandle >/dev/null 2>&1; then
    echo 'Expected /chosen without a phandle' >&2
    exit 1
fi
fdtput -t x ack-labelled.dtb /chosen phandle "$phandle"
fdtput -c ack-labelled.dtb /__symbols__
fdtput -t s ack-labelled.dtb /__symbols__ tb371fc_boot_chosen /chosen
sed 's@target-path = "/chosen";@target = <\&tb371fc_boot_chosen>;@' ../test-269-stock-index2-isolation/entry-2.dts > entry-2.dts
dtc -q -I dts -O dtb -o entry-2.dtbo entry-2.dts
old=../test-260-ack-dtb-only/stock-overlay-2.dtbo
fdtput -t s entry-2.dtbo / model "$(fdtget -t s "$old" / model)"
read -ra compatible <<< "$(fdtget -t s "$old" / compatible)"
fdtput -t s entry-2.dtbo / compatible "${compatible[@]}"
fdtput -t x entry-2.dtbo / qcom,board-id b 0
for field in model compatible qcom,board-id; do
    test "$(fdtget -t bx "$old" / "$field")" = "$(fdtget -t bx entry-2.dtbo / "$field")"
done
test "$(fdtget -ts entry-2.dtbo /__fixups__ tb371fc_boot_chosen)" = '/fragment@0:target:0'
test "$(fdtget -ts ack-labelled.dtb /__symbols__ tb371fc_boot_chosen)" = '/chosen'
fdtoverlay -i ack-labelled.dtb -o merged.dtb entry-2.dtbo
test "$(fdtget -ts merged.dtb /chosen tb371fc,dtbo-control)" = entry-2
fdtput -d merged.dtb /chosen tb371fc,dtbo-control
fdtput -d merged.dtb /chosen phandle
fdtput -r merged.dtb /__symbols__
diff -u <(dtc -q -s -I dtb -O dts "$base") <(dtc -q -s -I dtb -O dts merged.dtb)
sha256sum ack-labelled.dtb entry-2.dtbo
