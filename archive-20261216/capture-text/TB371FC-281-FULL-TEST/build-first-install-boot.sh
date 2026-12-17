#!/bin/bash
set -euo pipefail
out=/mnt/d/capture/TB371FC-281-FULL-TEST
pkg=/mnt/d/capture/test-281-native-fast-persistent/dot-github-handoff
src=$pkg/usb-r1
parent=$src/test-281-usb-udc-r1-boot-a.img
repo=$pkg/checkout
gen=/var/tmp/tb371fc-222-fbe-quota.kgMWlt/usr/gen_init_cpio
work=$(mktemp -d /var/tmp/tb371fc-install-boot.XXXXXX)
cd "$work"
printf '%s  %s\n' 36ff107a7c043879fe9700fb951906bf3ca651b6df906bcd85defb5f1664225f "$parent" | sha256sum -c
sed 's/ae16dbeccdcb928a4f616fd91e0a7a62013e5fe77374b77d7464998005e2d112/36ff107a7c043879fe9700fb951906bf3ca651b6df906bcd85defb5f1664225f/' "$src/pack_usb_r1.py" > pack_initial.py
python3 -B - "$parent" <<'PY'
import sys
from pathlib import Path
from pack_initial import split
Path("normal.gz").write_bytes(split(Path(sys.argv[1]).read_bytes())[2])
PY
gzip -dc normal.gz | cpio --quiet -i --to-stdout bin/vendor-overlay.erofs > prior.erofs
mkdir prior stage check
trap 'for m in check prior; do if mountpoint -q "$m"; then umount "$m"; fi; done' EXIT
mount -t erofs -o ro,loop prior.erofs prior
cp -a prior/. stage/
test stage/etc/fstab.qcom -ef stage/etc/fstab.tb371fc
python3 -B - <<'PY'
from pathlib import Path
p=Path("stage/etc/fstab.tb371fc")
b=p.read_bytes(); rows=b.splitlines(keepends=True)
count=0
for i,row in enumerate(rows):
 if row.startswith(b"/dev/block/by-name/userdata /data f2fs "):
  assert b"metadata_encryption=" in row and b"formattable" not in row and row.endswith(b"\n")
  rows[i]=row[:-1]+b",formattable\n"; count+=1
assert count==1
p.write_bytes(b"".join(rows))
PY
touch -r prior/etc/fstab.tb371fc stage/etc/fstab.tb371fc
mkfs.erofs --quiet -T 0 -U 1a69db34-f55b-4f53-afae-31e1a36b27be --mount-point=/vendor initial.erofs stage
mount -t erofs -o ro,loop initial.erofs check
test check/etc/fstab.qcom -ef check/etc/fstab.tb371fc
cmp stage/etc/fstab.tb371fc check/etc/fstab.tb371fc
cmp prior/etc/init/hw/init.target.rc check/etc/init/hw/init.target.rc
diff -q prior/bin/tb371fc-autoconfig.sh check/bin/tb371fc-autoconfig.sh
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" normal.gz "$gen" initial.gz --replace "bin/vendor-overlay.erofs=$work/initial.erofs"
for f in init fstab.tb371fc bin/tb371fc-android-guard; do
 gzip -dc normal.gz | cpio --quiet -i --to-stdout "$f" > original
 gzip -dc initial.gz | cpio --quiet -i --to-stdout "$f" | cmp - original
done
gzip -dc initial.gz | cpio --quiet -i --to-stdout bin/vendor-overlay.erofs | cmp - initial.erofs
python3 -B "$work/pack_initial.py" "$parent" initial.gz "$out/boot-first-install-a.img"
cp "$parent" "$out/boot-normal-a.img"
cp "$pkg/assets/dtbo-274-entry2-for-281.img" "$out/dtbo-a.img"
test ! -e "$out/metadata-empty.ext4"
truncate -s 16777216 "$out/metadata-empty.ext4"
mke2fs -q -F -t ext4 -b 4096 -m 0 -L TB371FC_META -U 92d30228-2193-47b7-8bc2-82b52c2b9545 "$out/metadata-empty.ext4"
e2fsck -fn "$out/metadata-empty.ext4"
debugfs -R 'ls -p /' "$out/metadata-empty.ext4" 2>/dev/null
python3 -B /mnt/d/capture/test-180-ack-ufs-readonly/avbtool-a16.py make_vbmeta_image --algorithm NONE --flags 3 --padding_size 4096 --output "$out/vbmeta-test-a.img"
python3 -B /mnt/d/capture/test-180-ack-ufs-readonly/avbtool-a16.py info_image --image "$out/vbmeta-test-a.img"
sha256sum "$out"/{boot-first-install-a.img,boot-normal-a.img,dtbo-a.img,metadata-empty.ext4,vbmeta-test-a.img}

