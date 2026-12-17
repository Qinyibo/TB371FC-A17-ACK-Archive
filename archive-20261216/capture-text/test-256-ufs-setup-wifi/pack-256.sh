#!/usr/bin/env bash
set -euo pipefail
d=/mnt/d/capture/test-256-ufs-setup-wifi
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
base=/mnt/d/capture/test-255-ufs-wlan/test-255.img
mk=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
gen=/var/tmp/tb371fc-222-fbe-quota.kgMWlt/usr/gen_init_cpio
cd "$(mktemp -d /var/tmp/tb371fc-256-setup.XXXXXX)"
printf '%s  %s\n' 8b2b77c84726b91e7e3d946164cd5d4a75fc48c9fe5589108aa79e2e61c36b9e "$base" | sha256sum -c
python3 -B "$mk/unpack_bootimg.py" --boot_img "$base" --out old > before.header
mkdir old/tree
gzip -dc old/ramdisk | (cd old/tree; cpio --quiet -idm --no-absolute-filenames)
grep -nE 'TB371FC.*RETURN|tb371fc-reboot|sleep [0-9]+|android-guard relay' old/tree/init
for seconds in 120 420; do
    aarch64-linux-gnu-gcc -static -s -O2 -Wall -Wextra -Werror "-DTB371FC_RETURN_AT=$seconds" \
        "$repo/tools/ack-workflow/android-guard.c" -o "guard-$seconds"
done
cmp old/tree/bin/tb371fc-android-guard guard-120
sha256sum guard-120 guard-420
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" old/ramdisk "$gen" ramdisk.gz --replace bin/tb371fc-android-guard=guard-420
cmdline=$(sed -n 's/^command line args: //p' before.header)
python3 -B "$mk/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel old/kernel --dtb old/dtb --ramdisk ramdisk.gz --cmdline "$cmdline" --output test-256.img
python3 -B "$mk/unpack_bootimg.py" --boot_img test-256.img --out new > after.header
diff -u <(sed '/^ramdisk size:/d' before.header) <(sed '/^ramdisk size:/d' after.header)
cmp old/kernel new/kernel
cmp old/dtb new/dtb
mkdir new/tree
gzip -dc new/ramdisk | (cd new/tree; cpio --quiet -idm --no-absolute-filenames)
diff -qr --no-dereference --exclude=tb371fc-android-guard --exclude=dev old/tree new/tree
for rev in old new; do
    (cd "$rev/tree"; find . -type b -o -type c | LC_ALL=C sort | xargs -r stat -c '%n %t:%T %a %u:%g') > "$rev.dev"
    (cd "$rev/tree"; find . -printf '%P %y %m %U:%G %l\n' | LC_ALL=C sort) > "$rev.modes"
done
cmp old.dev new.dev
cmp old.modes new.modes
cmp guard-420 new/tree/bin/tb371fc-android-guard
test "$(stat -c %s test-256.img)" -lt 104857600
install -m0644 test-256.img after.header guard-120 guard-420 "$d/"
(cd "$d"; sha256sum test-256.img > SHA256SUMS; sha256sum -c SHA256SUMS; cat SHA256SUMS)
