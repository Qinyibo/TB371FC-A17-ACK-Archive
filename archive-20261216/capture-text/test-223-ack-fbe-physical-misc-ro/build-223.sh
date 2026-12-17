#!/bin/bash
set -euo pipefail
src=/mnt/d/capture/test-221-ack-fbe-scratch-misc
dst=/mnt/d/capture/test-223-ack-fbe-physical-misc-ro
tools=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
work=$(mktemp -d /var/tmp/tb371fc-223.XXXXXX)
cd "$work"
(cd "$src"; sha256sum -c SHA256SUMS)
python3 -B "$tools/unpack_bootimg.py" --boot_img "$src/test-221.img" --out base > base.header
cp base/dtb stage.dtb
node=/firmware/android/fstab/misc
test "$(fdtget -ts stage.dtb "$node" dev)" = /dev/block/loop3
test "$(fdtget -ts stage.dtb "$node" type)" = emmc
fdtput -ts stage.dtb "$node" dev /dev/block/by-name/misc
test "$(fdtget -ts stage.dtb "$node" dev)" = /dev/block/by-name/misc
diff -u <(dtc -q -s -I dtb -O dts base/dtb) <(dtc -q -s -I dtb -O dts stage.dtb) > "$dst/dtb.diff" || test "$?" = 1
test "$(awk '/^[+-][[:space:]]+dev =/ {n++} END {print n}' "$dst/dtb.diff")" -eq 2
test "$(awk '/^[+-][[:space:]]/ {n++} END {print n}' "$dst/dtb.diff")" -eq 2
cmdline=$(sed -n 's/^command line args: //p' base.header)
python3 -B "$tools/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel base/kernel --dtb stage.dtb --ramdisk base/ramdisk --cmdline "$cmdline" --output test-223.img
python3 -B "$tools/unpack_bootimg.py" --boot_img test-223.img --out checked > "$dst/unpack.log"
cmp base/kernel checked/kernel
cmp stage.dtb checked/dtb
cmp base/ramdisk checked/ramdisk
diff -u <(sed '/^dtb size:/d' base.header) <(sed '/^dtb size:/d' "$dst/unpack.log")
test "$(stat -c %s test-223.img)" -le 104857600
install -m0644 test-223.img "$dst"
(cd "$dst"; sha256sum test-223.img > SHA256SUMS; sha256sum -c SHA256SUMS; cat SHA256SUMS)
