#!/bin/bash
set -euo pipefail
dst=/mnt/d/capture/test-229-scratch-pdb-traverse
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
mk=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
gen=/var/tmp/ack-61865-build/out/usr/gen_init_cpio
base=/mnt/d/capture/test-227-ack-return-adb/test-227.img
work=$(mktemp -d /var/tmp/tb371fc-229.XXXXXX)
cd "$work"
printf '%s  %s\n' 15195443f3be3f950b74211d329547277478921ea24cc7e66e40ab7ecc9dff69 "$base" | sha256sum -c
python3 -B "$mk/unpack_bootimg.py" --boot_img "$base" --out base > baseline-header
mkdir old new
(cd old; gzip -dc ../base/ramdisk | cpio --quiet -idm --no-absolute-filenames)
flags=(-O2 -static -s -Wall -Wextra -Werror)
aarch64-linux-gnu-gcc "${flags[@]}" -DTB371FC_RETURN_AT=65 "$repo/tools/ack-workflow/android-guard.c" -o guard65
cmp guard65 old/bin/tb371fc-android-guard
aarch64-linux-gnu-gcc "${flags[@]}" -DTB371FC_RETURN_AT=120 "$repo/tools/ack-workflow/android-guard.c" -o guard120
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" base/ramdisk "$gen" ramdisk.gz \
    --replace "bin/tb371fc-android-guard=$work/guard120"
cmdline=$(sed -n 's/^command line args: //p' baseline-header)
python3 -B "$mk/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel base/kernel --dtb base/dtb --ramdisk ramdisk.gz --cmdline "$cmdline" --output test-229.img
python3 -B "$mk/unpack_bootimg.py" --boot_img test-229.img --out verify > "$dst/unpack.log"
diff -u <(sed '/^ramdisk size:/d' baseline-header) <(sed '/^ramdisk size:/d' "$dst/unpack.log")
cmp base/kernel verify/kernel
cmp base/dtb verify/dtb
cmp ramdisk.gz verify/ramdisk
(cd new; gzip -dc ../verify/ramdisk | cpio --quiet -idm --no-absolute-filenames)
cmp guard120 new/bin/tb371fc-android-guard
diff -qr --no-dereference --exclude=tb371fc-android-guard --exclude=dev old new
diff -u <(cd old; find dev -printf '%P %y %m %l\n' | LC_ALL=C sort) \
    <(cd new; find dev -printf '%P %y %m %l\n' | LC_ALL=C sort)
diff -u <(cd old; find dev \( -type b -o -type c \) -exec stat -c '%n %t:%T' {} + | LC_ALL=C sort) \
    <(cd new; find dev \( -type b -o -type c \) -exec stat -c '%n %t:%T' {} + | LC_ALL=C sort)
test "$(stat -c %s test-229.img)" -le 104857600
install -m0644 test-229.img "$dst"
(cd "$dst"; sha256sum test-229.img > SHA256SUMS; sha256sum -c SHA256SUMS; cat SHA256SUMS)
