set -euo pipefail
cd "$VENC"
mkdir firmware-check
cd firmware-check
mkdir -p device/lenovo vendor/lenovo/tb371fc
ln -s "$B" device/lenovo/tb371fc
BOARD=$B
RAMDISK="$REPRO/vendor-audit/ss03-firmware"
PHYSICAL_VENDOR="$FP/vendor10/proprietary"
INPUTS=$PWD/inputs
board_vendor=vendor/lenovo/tb371fc
python3 -B "$BOARD/tools/extract-inputs.py" "$RAMDISK" "$PHYSICAL_VENDOR" --output "$INPUTS"
test ! -e "$board_vendor/proprietary"
cp -a "$INPUTS/vendor" "$board_vendor/proprietary"
cp -a "$INPUTS/ramdisk/lib/firmware/ath11k" "$board_vendor/proprietary/firmware/"
cp -a "$INPUTS/ramdisk/lib/firmware/qcom/tb371fc" "$board_vendor/proprietary/firmware/qcom/"
echo 'TARGET_COPY_OUT_VENDOR := vendor' > Makefile
sed -n '/^tb371fc_inputs :=/,/^    vendor\/lenovo\/tb371fc\/proprietary\/.*TARGET_COPY_OUT_VENDOR/p' "$B/device.mk" >>Makefile
printf 'all:\n\t@printf "%%s\\n" $(PRODUCT_COPY_FILES)\n' >>Makefile
make -f Makefile >copies.txt
python3 -B - <<'PY'
from pathlib import Path
from hashlib import sha256
import os
rows=[l.split(':') for l in Path('copies.txt').read_text().splitlines()]
files={dst:Path(src) for src,dst in rows}
pins=Path('device/lenovo/tb371fc/migration/first-stage/firmware.sha256')
expect={'vendor/'+p[4:]:d for d,p in map(str.split,pins.read_text().splitlines()) if p.startswith('lib/firmware/qcom/tb371fc/venus.')}
assert len(files)==len(rows) and all(p.is_file() for p in files.values())
assert len(expect)==11 and {d for d in files if '/venus.' in d}==expect.keys()
def verify(cfg):
 for dst,digest in expect.items():
  if dst not in cfg or sha256(cfg[dst].read_bytes()).hexdigest()!=digest:raise ValueError(dst)
old={dst:f for dst,f in files.items() if dst not in expect}
assert any('/ath11k/' in f for f in old)
for path in old:
 src=Path(os.environ['UG'])/'mounted'/path[7:]
 assert src.is_file() and files[path].read_bytes()==src.read_bytes(),str(src)
for case in ['venus.mdt','venus.b09']:
 bad=dict(files)
 del bad['vendor/firmware/qcom/tb371fc/'+case]
 try:verify(bad)
 except ValueError as exc:print('negative rejected missing',exc)
 else:raise AssertionError('bad list accepted')
verify(files)
print('paths',len(rows),'existing unchanged',len(old),'Venus pins',len(expect),'bytes',sum(files[k].stat().st_size for k in expect))
PY
