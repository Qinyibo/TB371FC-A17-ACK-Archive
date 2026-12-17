#!/usr/bin/env bash
set -euo pipefail
d=/mnt/d/capture/test-255-ufs-wlan
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
mk=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
gen=/var/tmp/tb371fc-222-fbe-quota.kgMWlt/usr/gen_init_cpio
symvers=/var/tmp/tb371fc-251-splash.cqJyne/objects/upper/vmlinux.symvers
reference=/var/tmp/tb371fc-ack-wlan-michael.oaH8wY/runtime/lib/firmware/ath11k/QCA6390/hw2.0
w=$(cat "$d/work-path")
[[ $w == /var/tmp/tb371fc-255-wlan.* ]]
cd "$w"
for file in amss.bin board-2.bin m3.bin; do
    cmp "$reference/$file" "old/tree/lib/firmware/ath11k/QCA6390/hw2.0/$file"
done
sha256sum old/tree/lib/firmware/ath11k/QCA6390/hw2.0/*.bin | tee "$d/firmware.sha256"
mkdir check
ln -s "$w/old/tree/bin/tb371fc-wlan" check/modules
cp old/tree/bin/tb371fc-wlan/modules.load check/
modinfo -F vermagic old/tree/bin/panel-novatek-nt36523.ko | cut -d ' ' -f 1 > check/kernel.release
python3 -B "$repo/tools/ack-workflow/verify-wlan-modules.py" "$symvers" check | tee "$d/module-verification.txt"
python3 -B - "$repo/tools/ack-workflow/add-wlan-to-initramfs.py" <<'PY'
from pathlib import Path
import runpy
import sys

load = runpy.run_path(sys.argv[1])["LOAD_WLAN"].replace("sd_report ", "log ")
load = load.replace('if ! "$bb" insmod', 'if ! "$bb" timeout -s KILL 6 "$bb" insmod')
source = Path("old/tree/init").read_text()
anchor = 'log "native first-stage device=$("$bb" readlink -f /sys/class/block/sda)"\n'
assert source.count(anchor) == 1
Path("init.wlan").write_text(source.replace(anchor, load + "\n" + anchor))
PY
sh -n init.wlan
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" old/ramdisk "$gen" ramdisk.gz --replace init=init.wlan
diff -u old/tree/init init.wlan > wifi-init.diff || test "$?" = 1
head_cmd=$(sed -n 's/^command line args: //p' before.header)
python3 -B "$mk/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel old/kernel --dtb old/dtb --ramdisk ramdisk.gz --cmdline "$head_cmd" --output test-255.img
python3 -B "$mk/unpack_bootimg.py" --boot_img test-255.img --out new > after.header
diff -u <(sed '/^ramdisk size:/d' before.header) <(sed '/^ramdisk size:/d' after.header)
cmp old/kernel new/kernel
cmp old/dtb new/dtb
mkdir new/tree
gzip -dc new/ramdisk | (cd new/tree; cpio --quiet -idm --no-absolute-filenames)
diff -qr --no-dereference --exclude=init --exclude=dev old/tree new/tree
for rev in old new; do
    (cd "$rev/tree"; find . -type b -o -type c | LC_ALL=C sort | xargs -r stat -c '%n %t:%T %a %u:%g') > "$rev.dev"
    (cd "$rev/tree"; find . -printf '%P %y %m %U:%G %l\n' | LC_ALL=C sort) > "$rev.modes"
done
cmp old.dev new.dev
cmp old.modes new.modes
cmp init.wlan new/tree/init
test "$(stat -c %s test-255.img)" -lt 104857600
install -m0644 test-255.img after.header wifi-init.diff "$d/"
(cd "$d"; sha256sum test-255.img > SHA256SUMS; sha256sum -c SHA256SUMS; cat SHA256SUMS)
