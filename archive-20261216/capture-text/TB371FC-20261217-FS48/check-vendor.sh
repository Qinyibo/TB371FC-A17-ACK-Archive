#!/bin/bash
set -euo pipefail
cd "$X"
mount --make-rprivate /
test "$(wc -l <gate/check.tsv)" = 292
cmp unpack/kernel "$O"/out/arch/arm64/boot/Image.gz
cmp rd/lib/modules/modules.load "$B/dp-link-01/dp/boot.load"
cmp "$B/dp-link-01/dp/boot.load" /mnt/d/capture/TB371FC-20261215-P0/USB3/DockWR02/proof/dp/boot.load
gt=$X/artifacts/aosp17/kernel/unified
mkdir -p "$gt" "$X/artifacts/aosp17/device/lenovo" baseline candidate sys
if ! test -L "$X/artifacts/aosp17/device/lenovo/tb371fc"; then ln -s "$R/aosp17/device/lenovo/tb371fc" "$X/artifacts/aosp17/device/lenovo/tb371fc"; fi
cp "$U"/{check-vendor.py,venus.sha256,vendor.list} "$gt/"
cp "$B/dp-link-01/dp/boot.load" "$gt/"
cmp "$U/check-vendor.py" "$gt/check-vendor.py"
export SOURCE_DATE_EPOCH=1796963693
pack() {
 "$H/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 --mount-point=/vendor --fs-config-file=fsconfig "$1" vendor >"$1.log"
}
if [ ! -f control.img ]; then
 test ! -e vendor
 cp -a "$PRE/vendor" vendor
 cp "$PRE/fsconfig" fsconfig
 cmp vendor/etc/fstab.tb371fc "$C/vendor-fstab.txt"
 pack control.img
fi
cmp control.img "$V"
echo CONTROL_REPRODUCED
cat "$R/aosp17/device/lenovo/tb371fc/rootdir/fstab.tb371fc" >vendor/etc/fstab.tb371fc
python3 - <<'PY'
from pathlib import Path
import os
a=(Path(os.environ["C"])/"vendor-fstab.txt").read_bytes()
b=Path('vendor/etc/fstab.tb371fc').read_bytes()
assert a.count(b'latemount,wait,fileencryption=')==1 and b==a.replace(b'latemount,wait,fileencryption=',b'latemount,wait,check,fileencryption=')
PY
pack vendor-fs48.img
test "$(stat -c %s vendor-fs48.img)" -le 580661248
pack repeat.img
cmp repeat.img vendor-fs48.img
"$H/fsck.erofs" --extract vendor-fs48.img
mount -t erofs -o ro,loop,nodev,nosuid,noexec "$V" baseline
mount -t erofs -o ro,loop,nodev,nosuid,noexec vendor-fs48.img candidate
mount -t erofs -o ro,loop,nodev,nosuid,noexec "$S" sys
python3 -B "$gt/check-vendor.py" candidate "$X"
python3 - <<'PY'
from pathlib import Path
import os
s=Path(os.environ['P']+'/inventory_check.py').read_text()
exec(s[:s.index('old,new,apk=')])
a,b=inventory(Path('baseline')),inventory(Path('candidate'))
assert a.keys()==b.keys() and len(a)==696
changed=[k for k in a if a[k]!=b[k]]
assert changed==['etc/fstab.tb371fc'],changed
k=changed[0]
assert a[k][:4]==b[k][:4]
for k in a:
 x,y=[(Path(z)/k).lstat() for z in ['baseline','candidate']]
 assert (x.st_nlink,x.st_rdev)==(y.st_nlink,y.st_rdev)
print("ONLY_CHANGED",changed,"labels modes attrs uid/gid links preserved")
PY
cmp candidate/etc/fstab.tb371fc "$R/aosp17/device/lenovo/tb371fc/rootdir/fstab.tb371fc"
LIVE=$B/dock-wr01-02/pno01after-live.y4nT
mkdir -p vintf
for p in odm apex product system_ext; do ln -sfn "$LIVE/$p" "vintf/$p"; done
ln -sfn "$X/candidate" vintf/vendor
ln -sfn "$X/sys/system" vintf/system
test "$(stat -c %a sys/system/bin/fsck.f2fs)" = 755
sha256sum sys/system/bin/fsck.f2fs "$A"/out/target/product/tb371fc/system/bin/fsck.f2fs
bash "$U/check-c208-vintf.sh" "$X/vintf" "$O/out/.config" >vintf.log 2>&1
tail -1 vintf.log
grep -qx COMPATIBLE vintf.log
sha256sum vendor-fs48.img repeat.img
stat -c '%n %s' vendor-fs48.img
echo FS48_OFFLINE_PASS

