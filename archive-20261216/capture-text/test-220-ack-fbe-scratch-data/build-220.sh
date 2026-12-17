#!/bin/bash
set -euo pipefail
src=/mnt/d/capture/test-219-ack-fbe-scratch-data
dst=/mnt/d/capture/test-220-ack-fbe-scratch-data
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
tools=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
gen=/var/tmp/ack-61865-build/out/usr/gen_init_cpio
work=$(mktemp -d /var/tmp/tb371fc-220.XXXXXX)
cd "$work"
(cd "$src"; sha256sum -c SHA256SUMS)
python3 -B "$tools/unpack_bootimg.py" --boot_img "$src/test-219.img" --out base > base.header
mkdir initroot verified
(cd initroot; gzip -dc ../base/ramdisk | cpio --quiet -idm --no-absolute-filenames init)
python3 -B - <<'PY'
from pathlib import Path
source = Path("initroot/init").read_text()
old = '"$bb" dd if=/dev/zero of="$scratch_data" bs=1 count=0 seek=1073741824 || stop \'scratch data allocation failed\''
new = '''if ! /bin/tb371fc-scratch-data; then
    log 'scratch data allocation failed'
    /bin/tb371fc-reboot
    stop 'scratch data return failed'
fi'''
assert source.count(old) == 1
Path("init").write_text(source.replace(old, new))
PY
sh -n init
aarch64-linux-gnu-gcc -O2 -static -s -Wall -Wextra -Werror "$dst/scratch-data.c" -o scratch-data
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" base/ramdisk "$gen" ramdisk.gz \
    --replace init=init --add-executable bin/tb371fc-scratch-data=scratch-data
cmdline=$(sed -n 's/^command line args: //p' base.header)
python3 -B "$tools/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel base/kernel --dtb base/dtb --ramdisk ramdisk.gz --cmdline "$cmdline" --output test-220.img
python3 -B "$tools/unpack_bootimg.py" --boot_img test-220.img --out readback > "$dst/unpack.log"
cmp base/kernel readback/kernel
cmp base/dtb readback/dtb
cmp ramdisk.gz readback/ramdisk
diff -u <(sed '/^ramdisk size:/d' base.header) <(sed '/^ramdisk size:/d' "$dst/unpack.log")
(cd verified; gzip -dc ../readback/ramdisk | cpio --quiet -idm --no-absolute-filenames init bin/tb371fc-scratch-data)
cmp scratch-data verified/bin/tb371fc-scratch-data
cmp init verified/init
test "$(stat -c %s test-220.img)" -le 104857600
install -m0644 test-220.img "$dst"
(cd "$dst"; sha256sum test-220.img > SHA256SUMS; sha256sum -c SHA256SUMS; cat SHA256SUMS)
