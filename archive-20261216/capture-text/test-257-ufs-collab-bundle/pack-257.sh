#!/usr/bin/env bash
set -euo pipefail
d=/mnt/d/capture/test-257-ufs-collab-bundle
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
previous=/mnt/d/capture/test-256-ufs-setup-wifi
base=/mnt/d/capture/test-255-ufs-wlan/test-255.img
mk=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
gen=/var/tmp/tb371fc-222-fbe-quota.kgMWlt/usr/gen_init_cpio
cd "$(mktemp -d /var/tmp/tb371fc-257-bundle.XXXXXX)"
printf '%s  %s\n' 8b2b77c84726b91e7e3d946164cd5d4a75fc48c9fe5589108aa79e2e61c36b9e "$base" \
    52dce4b72b22266bce29602df7c9e142798bff39c3fb3df10d86a9c8cc602cfd "$previous/guard-420" | sha256sum -c
python3 -B "$mk/unpack_bootimg.py" --boot_img "$base" --out old > before.header
python3 -B - "$repo/scripts/prepare-tb371fc-kexec-memory.py" <<'PY'
import pathlib, runpy, subprocess, sys
module = runpy.run_path(sys.argv[1])
dt = pathlib.Path("old/dtb")
start, end = 0x1d3000000, 0x1d8000000
cells = subprocess.check_output(["fdtget", "-tx", dt, "/memory@80000000", "reg"], text=True).split()
assert any(lo <= start < end <= hi for lo, hi in module["decode_ranges"](cells))
assert not any(lo < end and start < hi for lo, hi in module["fdt_reserved_ranges"](dt, "fdtget"))
print("80 MiB in an original /memory bank without overlap with existing reservations")
PY
dtc -q -I dtb -O dts -o base.dts old/dtb
cat base.dts "$d/high-memory.dtsi" > board.dts
dtc -q -I dts -O dtb -o board.dtb board.dts
for f in old/dtb board.dtb; do dtc -q -s -I dtb -O dts -o "${f##*/}.sorted" "$f"; done
diff -u dtb.sorted board.dtb.sorted > board.diff || test "$?" = 1
test "$(grep -c '^+' board.diff)" -eq 6
test "$(grep -c '^-' board.diff)" -eq 1
test "$(fdtget -tx board.dtb /reserved-memory/high-memory-guard@1d3000000 reg)" = "1 d3000000 0 5000000"
test "$(fdtget -tx board.dtb /soc@0/pinctrl@f100000 gpio-reserved-ranges)" = "1c 4"
mkdir old/tree
gzip -dc old/ramdisk | (cd old/tree; cpio --quiet -idm --no-absolute-filenames)
cmp "$previous/guard-120" old/tree/bin/tb371fc-android-guard
python3 -B - <<'PY'
from pathlib import Path
data=Path("old/tree/init").read_text()
old='(/bin/busybox sleep 130; /bin/tb371fc-reboot; /bin/busybox reboot -f) &'
assert data.count(old) == 1
Path("init.extended").write_text(data.replace(old, old.replace("sleep 130", "sleep 450")))
PY
sh -n init.extended
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" old/ramdisk "$gen" ramdisk.gz \
    --replace init=init.extended --replace "bin/tb371fc-android-guard=$previous/guard-420"
cmdline=$(sed -n 's/^command line args: //p' before.header)
[[ $cmdline == *" mem=4608M "* ]]
new_cmdline=${cmdline/ mem=4608M / }
test "${#new_cmdline}" -lt 512
python3 -B "$mk/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel old/kernel --dtb board.dtb --ramdisk ramdisk.gz --cmdline "$new_cmdline" --output test-257.img
python3 -B "$mk/unpack_bootimg.py" --boot_img test-257.img --out new > after.header
diff -u <(sed '/^command line args:/d; /^ramdisk size:/d; /^dtb size:/d' before.header) \
    <(sed '/^command line args:/d; /^ramdisk size:/d; /^dtb size:/d' after.header)
test "$(sed -n 's/^command line args: //p' after.header)" = "$new_cmdline"
cmp old/kernel new/kernel
cmp board.dtb new/dtb
mkdir new/tree
gzip -dc new/ramdisk | (cd new/tree; cpio --quiet -idm --no-absolute-filenames)
diff -qr --no-dereference --exclude=init --exclude=tb371fc-android-guard --exclude=dev old/tree new/tree
for rev in old new; do
    (cd "$rev/tree"; find . -type b -o -type c | LC_ALL=C sort | xargs -r stat -c '%n %t:%T %a %u:%g') > "$rev.dev"
    (cd "$rev/tree"; find . -printf '%P %y %m %U:%G %l\n' | LC_ALL=C sort) > "$rev.modes"
done
cmp old.dev new.dev
cmp old.modes new.modes
cmp init.extended new/tree/init
cmp "$previous/guard-420" new/tree/bin/tb371fc-android-guard
test "$(stat -c %s test-257.img)" -lt 104857600
install -m0644 test-257.img board.dtb after.header board.diff "$d/"
(cd "$d"; sha256sum test-257.img board.dtb > SHA256SUMS; sha256sum -c SHA256SUMS; cat SHA256SUMS)
