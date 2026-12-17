#!/usr/bin/env bash
set -euo pipefail
d=/mnt/d/capture/test-254-ufs-touch
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
base=/mnt/d/capture/test-253-ack-splash-log-primary/test-253.img
mk=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
gen=/var/tmp/tb371fc-222-fbe-quota.kgMWlt/usr/gen_init_cpio
w=$(cat "$d/work-path")
[[ $w == /var/tmp/tb371fc-254-touch.* ]]
cd "$w"
printf '%s  %s\n' 31fa62365c2a4169588364cc3d06d7cb86f53c2007137fb84bdf0150f28b1836 "$base" | sha256sum -c
printf '%s  %s\n' f61669c7b6531da3b579123cde055b11c8f3093500003f02cb3976bb1931b312 old/tree/bin/nt36523_ts.ko \
    9e8642c6c0d2f27a99d64e318b9fefa41c507356008ead7c15bc4aba18c36574 "$d/novatek_ts_tm_fw_6.bin" | sha256sum -c
cp "$d/novatek_ts_tm_fw_6.bin" touch-firmware
mkdir -p tree
gzip -dc old/ramdisk | (cd tree; cpio --quiet -idm --no-absolute-filenames)
install -m0644 touch-firmware tree/lib/firmware/novatek_ts_tm_fw_6.bin
python3 -B - "$repo/tools/ack-workflow/repack-initramfs.py" <<'PY'
import pathlib, runpy, sys

boot = pathlib.Path("tree/init")
source = boot.read_text()
original = "    log 'TB371FC_NATIVE_PANEL_MODULES_LOADED'\n"
assert source.count(original) == 1
probe = """    if "$bb" timeout -s KILL 4 "$bb" insmod /bin/nt36523_ts.ko; then
        log 'TB371FC_NATIVE_TOUCH_MODULE_LOADED'
    else
        log 'TB371FC_NATIVE_TOUCH_MODULE_FAILED'
    fi
"""
boot.write_text(source.replace(original, original + probe))
runpy.run_path(sys.argv[1])["build_listing"]("tree", "ramdisk.list")
PY
diff -u old/tree/init tree/init > init-touch.diff || test "$?" = 1
bash -n tree/init
"$gen" -t 0 ramdisk.list | gzip -n -9 > ramdisk.gz
head_cmd=$(sed -n 's/^command line args: //p' before.header)
test "$head_cmd" != "${head_cmd/log_buf_len=4M/}"
python3 -B "$mk/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel old/kernel --dtb old/dtb --ramdisk ramdisk.gz --cmdline "$head_cmd" --output test-254.img
python3 -B "$mk/unpack_bootimg.py" --boot_img test-254.img --out new > after.header
diff -u <(sed '/^ramdisk size:/d' before.header) <(sed '/^ramdisk size:/d' after.header)
cmp old/kernel new/kernel
cmp old/dtb new/dtb
mkdir new/tree
gzip -dc new/ramdisk | (cd new/tree; cpio --quiet -idm --no-absolute-filenames)
diff -qr --no-dereference --exclude=init --exclude=novatek_ts_tm_fw_6.bin --exclude=dev old/tree new/tree
for rev in old new; do
    (cd "$rev/tree"; find . -type b -o -type c | LC_ALL=C sort | xargs -r stat -c '%n %t:%T %a %u:%g') > "$rev.dev"
    (cd "$rev/tree"; find . -printf '%P %y %m %U:%G %l\n' | grep -v '^lib/firmware/novatek_ts_tm_fw_6.bin ' | LC_ALL=C sort) > "$rev.modes"
done
cmp old.dev new.dev
cmp old.modes new.modes
cmp tree/init new/tree/init
cmp touch-firmware new/tree/lib/firmware/novatek_ts_tm_fw_6.bin
test "$(stat -c %s test-254.img)" -lt 104857600
install -m0644 test-254.img after.header init-touch.diff "$d/"
(cd "$d"; sha256sum test-254.img > SHA256SUMS; sha256sum -c SHA256SUMS; cat SHA256SUMS)
