#!/bin/bash
set -euo pipefail
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
dst=/mnt/d/capture/test-225-ack-fbe-user0
base=/mnt/d/capture/test-222-ack-fbe-quota/test-222.img
mk=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
cpio_tool=/var/tmp/ack-61865-build/out/usr/gen_init_cpio
work=$(mktemp -d /var/tmp/tb371fc-user0-225.XXXXXX)
cd "$work"
printf '%s  %s\n' d17912bb4354a44eda6f5a487a06cd036c2d5b00c91c640c460353474978634c "$base" | sha256sum -c
python3 -B "$mk/unpack_bootimg.py" --boot_img "$base" --out base > before.header
mkdir old new
relative=bin/tb371fc-android-guard
(cd old; gzip -dc ../base/ramdisk | cpio --quiet -idm --no-absolute-filenames)
cflags=(-O2 -static -s -Wall -Wextra -Werror)
aarch64-linux-gnu-gcc "${cflags[@]}" -DTB371FC_RETURN_AT=14 "$repo/tools/ack-workflow/android-guard.c" -o guard14
cmp guard14 "old/$relative"
aarch64-linux-gnu-gcc "${cflags[@]}" -DTB371FC_RETURN_AT=30 "$repo/tools/ack-workflow/android-guard.c" -o guard30
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" base/ramdisk "$cpio_tool" ramdisk.gz --replace "$relative=$work/guard30"
cp base/dtb stage.dtb
pon=/soc@0/spmi@c440000/pmic@0/pon@800
test "$(fdtget -ts stage.dtb "$pon" compatible)" = qcom,pm8998-pon
test "$(fdtget -tx stage.dtb "$pon" mode-recovery)" = 1
test "$(fdtget -tx stage.dtb "$pon" mode-bootloader)" = 2
fdtput -tx stage.dtb "$pon" mode-recovery 2
test "$(fdtget -tx stage.dtb "$pon" mode-recovery)" = 2
diff -u <(dtc -q -s -I dtb -O dts base/dtb) <(dtc -q -s -I dtb -O dts stage.dtb) > "$dst/dtb.diff" || test "$?" = 1
test "$(awk '/^[+-][[:space:]]/ { n++; if ($0 !~ /mode-recovery = /) bad=1 } END {print n; exit bad}' "$dst/dtb.diff")" = 2
cmdline=$(sed -n 's/^command line args: //p' before.header)
python3 -B "$mk/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel base/kernel --dtb stage.dtb --ramdisk ramdisk.gz --cmdline "$cmdline" --output test-225.img
python3 -B "$mk/unpack_bootimg.py" --boot_img test-225.img --out after > "$dst/unpack.log"
cmp base/kernel after/kernel
cmp stage.dtb after/dtb
cmp ramdisk.gz after/ramdisk
diff -u <(sed '/^ramdisk size:/d; /^dtb size:/d' before.header) <(sed '/^ramdisk size:/d; /^dtb size:/d' "$dst/unpack.log")
(cd new; gzip -dc ../after/ramdisk | cpio --quiet -idm --no-absolute-filenames)
cmp guard30 "new/$relative"
diff -qr --no-dereference --exclude=tb371fc-android-guard --exclude=dev old new
diff -u <(cd old; find dev -printf '%P %y %m %l\n' | LC_ALL=C sort) \
    <(cd new; find dev -printf '%P %y %m %l\n' | LC_ALL=C sort)
diff -u <(cd old; find dev \( -type b -o -type c \) -exec stat -c '%n %t:%T' {} + | LC_ALL=C sort) \
    <(cd new; find dev \( -type b -o -type c \) -exec stat -c '%n %t:%T' {} + | LC_ALL=C sort)
test "$(stat -c %s test-225.img)" -le 104857600
install -m0644 test-225.img "$dst"
(cd "$dst"; sha256sum test-225.img > SHA256SUMS; sha256sum -c SHA256SUMS; cat SHA256SUMS)
