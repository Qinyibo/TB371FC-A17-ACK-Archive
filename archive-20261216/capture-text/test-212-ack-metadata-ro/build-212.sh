#!/bin/bash
set -euo pipefail
dst=/mnt/d/capture/test-212-ack-metadata-ro
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
reference=/mnt/d/capture/test-206-direct-ack-vbmeta-uevents/test-206.img
minimax=/mnt/d/capture/test-211-dtb-metadata-byname/test-211.img
tools=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
gen=/var/tmp/ack-61865-build/out/usr/gen_init_cpio
work=$(mktemp -d /var/tmp/tb371fc-212.XXXXXX)
cd "$work"
printf '%s  %s\n' fd1c7b398635f598555118f8897344be90b4106daeded12da36b23d04f71b08e "$reference" | sha256sum -c -
python3 -B "$tools/unpack_bootimg.py" --boot_img "$reference" --out base > base.header
python3 -B "$tools/unpack_bootimg.py" --boot_img "$minimax" --out audit > audit.header
cmp base/kernel audit/kernel
cmp base/ramdisk audit/ramdisk
diff -u <(sed '/^dtb size:/d' base.header) <(sed '/^dtb size:/d' audit.header)
cp base/dtb board.dtb
node=/firmware/android/fstab/metadata
fdtput -p -ts board.dtb "$node" fsmgr_flags wait,first_stage_mount
fdtput -ts board.dtb "$node" mnt_flags noatime,nosuid,nodev
fdtput -ts board.dtb "$node" type ext4
fdtput -ts board.dtb "$node" dev /dev/block/by-name/metadata
diff -u <(dtc -q -s -I dtb -O dts board.dtb) <(dtc -q -s -I dtb -O dts audit/dtb)
fdtput -ts board.dtb "$node" mnt_flags ro,noload,noatime,nosuid,nodev
aarch64-linux-gnu-gcc -O2 -static -s -Wall -Wextra -Werror -DTB371FC_RETURN_AT=11 \
    "$repo/tools/ack-workflow/android-guard.c" -o guard
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" base/ramdisk "$gen" ramdisk.gz \
    --replace bin/tb371fc-android-guard=guard
cmdline=$(sed -n 's/^command line args: //p' base.header)
python3 -B "$tools/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel base/kernel --dtb board.dtb --ramdisk ramdisk.gz --cmdline "$cmdline" --output test-212.img
python3 -B "$tools/unpack_bootimg.py" --boot_img test-212.img --out check > "$dst/unpack.log"
cmp check/kernel base/kernel
cmp check/dtb board.dtb
cmp check/ramdisk ramdisk.gz
diff -u <(sed '/^dtb size:/d; /^ramdisk size:/d' base.header) <(sed '/^dtb size:/d; /^ramdisk size:/d' "$dst/unpack.log")
test "$(fdtget -tx check/dtb /soc@0/pinctrl@f100000 gpio-reserved-ranges)" = '1c 4'
test "$(fdtget -tx check/dtb /soc@0/pinctrl@f100000 wakeup-parent)" = "$(fdtget -tx base/dtb /soc@0/pinctrl@f100000 wakeup-parent)"
test "$(fdtget -ts check/dtb "$node" mnt_flags)" = 'ro,noload,noatime,nosuid,nodev'
diff -u <(dtc -q -I dtb -O dts base/dtb) <(dtc -q -I dtb -O dts check/dtb) > "$dst/dtb.diff" || test "$?" = 1
mkdir old-root next-root
(cd old-root; gzip -dc ../base/ramdisk | cpio --quiet -idm --no-absolute-filenames)
(cd next-root; gzip -dc ../check/ramdisk | cpio --quiet -idm --no-absolute-filenames)
cmp guard next-root/bin/tb371fc-android-guard
diff -qr old-root next-root > "$dst/ramdisk.diff" || test "$?" = 1
test "$(cat "$dst/ramdisk.diff")" = 'Files old-root/bin/tb371fc-android-guard and next-root/bin/tb371fc-android-guard differ'
test "$(stat -c %s test-212.img)" -le 104857600
install -m0644 test-212.img "$dst/test-212.img"
(cd "$dst"; sha256sum test-212.img > SHA256SUMS; sha256sum -c SHA256SUMS)
cat "$dst/SHA256SUMS"
