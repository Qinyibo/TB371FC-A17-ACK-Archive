#!/bin/bash
set -euo pipefail
dst=/mnt/d/capture/test-215-ack-scratch-metadata-fbe
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
parent=/mnt/d/capture/test-213-ack-f2fs-ro/test-213.img
tools=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
gen=/var/tmp/ack-61865-build/out/usr/gen_init_cpio
work=$(mktemp -d /var/tmp/tb371fc-215.XXXXXX)
cd "$work"
printf '%s  %s\n' 5ca16497e530dc8a350b166a1464e0fecb5888b88947d8f06da1313a67d40171 "$parent" | sha256sum -c -
python3 -B "$tools/unpack_bootimg.py" --boot_img "$parent" --out parent > parent.header
mkdir initial final
(cd initial; gzip -dc ../parent/ramdisk | cpio --quiet -idm --no-absolute-filenames init)
printf '%s\n' 'Creating a fresh ext4 fixture in ext4 host scratch storage.'
truncate -s 16M metadata.img
mke2fs -q -F -t ext4 -b 4096 -L TB371FC_TEST_META -E lazy_itable_init=0,lazy_journal_init=0 metadata.img
e2fsck -fn metadata.img > "$dst/scratch-ext4-check.log" 2>&1
python3 -B - <<'PY'
from pathlib import Path
old = Path("initial/init").read_text()
anchor = '/bin/tb371fc-android-guard prepare > /dev/kmsg 2>&1 || stop \'test storage is not read-only\'\n'
assert old.count(anchor) == 1
setup = r"""
metadata_loop=/sys/class/block/loop7
[ -r "$metadata_loop/dev" ] || stop 'scratch metadata loop unavailable'
[ ! -e "$metadata_loop/loop/backing_file" ] || stop 'scratch metadata loop busy'
IFS=: read -r metadata_major metadata_minor < "$metadata_loop/dev" || stop 'scratch metadata dev number unavailable'
"$bb" mknod /dev/tb371fc-meta-loop b "$metadata_major" "$metadata_minor" || stop 'scratch metadata mknod failed'
"$bb" losetup /dev/tb371fc-meta-loop /tb371fc-test-metadata.img || stop 'scratch metadata attach failed'
read -r metadata_backing < "$metadata_loop/loop/backing_file" || stop 'scratch metadata backing unavailable'
read -r metadata_ro < "$metadata_loop/ro" || stop 'scratch metadata mode unavailable'
[ "$metadata_backing" = /tb371fc-test-metadata.img ] && [ "$metadata_ro" = 0 ] || stop 'scratch metadata mismatch'
log "TB371FC_NATIVE_SCRATCH_METADATA dev=loop7 backing=$metadata_backing ro=$metadata_ro"
"""
Path("init").write_text(old.replace(anchor, anchor + setup))
PY
sh -n init
aarch64-linux-gnu-gcc -O2 -static -s -Wall -Wextra -Werror -DTB371FC_RETURN_AT=13 \
    "$repo/tools/ack-workflow/android-guard.c" -o guard
cp parent/dtb board.dtb
metadata=/firmware/android/fstab/metadata
fdtput -ts board.dtb "$metadata" dev /dev/block/loop7
fdtput -ts board.dtb "$metadata" mnt_flags noatime,nosuid,nodev
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" parent/ramdisk "$gen" ramdisk.gz \
    --replace init=init --replace bin/tb371fc-android-guard=guard --replace tb371fc-test-metadata.img=metadata.img
cmdline=$(sed -n 's/^command line args: //p' parent.header)
python3 -B "$tools/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel parent/kernel --dtb board.dtb --ramdisk ramdisk.gz --cmdline "$cmdline" --output test-215.img
python3 -B "$tools/unpack_bootimg.py" --boot_img test-215.img --out check > "$dst/unpack.log"
cmp check/kernel parent/kernel
cmp check/dtb board.dtb
cmp check/ramdisk ramdisk.gz
diff -u <(sed '/^dtb size:/d; /^ramdisk size:/d' parent.header) <(sed '/^dtb size:/d; /^ramdisk size:/d' "$dst/unpack.log")
test "$(fdtget -tx check/dtb /soc@0/pinctrl@f100000 gpio-reserved-ranges)" = '1c 4'
test "$(fdtget -tx check/dtb /soc@0/pinctrl@f100000 wakeup-parent)" = "$(fdtget -tx parent/dtb /soc@0/pinctrl@f100000 wakeup-parent)"
(cd final; gzip -dc ../check/ramdisk | cpio --quiet -idm --no-absolute-filenames init bin/tb371fc-android-guard tb371fc-test-metadata.img)
cmp init final/init
cmp guard final/bin/tb371fc-android-guard
cmp metadata.img final/tb371fc-test-metadata.img
diff -u <(dtc -q -I dtb -O dts parent/dtb) <(dtc -q -I dtb -O dts check/dtb) > "$dst/dtb.diff" || test "$?" = 1
test "$(stat -c %s test-215.img)" -le 104857600
install -m0644 test-215.img "$dst/test-215.img"
(cd "$dst"; sha256sum test-215.img > SHA256SUMS; sha256sum -c SHA256SUMS)
cat "$dst/SHA256SUMS"
