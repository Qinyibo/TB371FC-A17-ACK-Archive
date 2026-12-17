#!/bin/bash
set -euo pipefail
if [[ $# != 1 ]]; then
    echo "usage: $0 AUDITED_GUARD_SOURCE" >&2
    exit 2
fi
source=$(realpath -e -- "$1")
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
dst=/mnt/d/capture/test-227-ack-return-adb
base=/mnt/d/capture/test-226-ack-fbe-panel/test-226.img
mk=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
cpio=/var/tmp/ack-61865-build/out/usr/gen_init_cpio
work=$(mktemp -d /var/tmp/tb371fc-pstore-227.XXXXXX)
cd "$work"
printf '%s  %s\n' de8e0626d439254f2d6d1dbbc86967bee3de2bdceb020d24534c01603e10694d "$base" | sha256sum -c
python3 -B "$mk/unpack_bootimg.py" --boot_img "$base" --out base > before.header
mkdir old new
relative=bin/tb371fc-android-guard
(cd old; gzip -dc ../base/ramdisk | command cpio --quiet -idm --no-absolute-filenames)
aarch64-linux-gnu-gcc -O2 -static -s -Wall -Wextra -Werror -DTB371FC_RETURN_AT=65 "$source" -o guard
file guard | grep -F 'ARM aarch64'
sha256sum "$source" guard > "$dst/guard-build.sha256"
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" base/ramdisk "$cpio" ramdisk.gz --replace "$relative=$work/guard"
before_cmdline=$(sed -n 's/^command line args: //p' before.header)
[[ " $before_cmdline " != *" androidboot.tb371fc_usb_adb="* ]]
config=/mnt/d/capture/test-222-ack-fbe-quota/.config
for symbol in SECURITY_LOCKDOWN_LSM SECURITY_YAMA SECURITY_LOADPIN SECURITY_SAFESETID; do
    grep -Fx "# CONFIG_$symbol is not set" "$config"
done
cmdline=$(printf '%s\n' "$before_cmdline" | sed 's/lockdown,yama,loadpin,safesetid,//')
test "$cmdline" != "$before_cmdline"
cmdline="$cmdline androidboot.tb371fc_usb_adb=1"
test "$(printf '%s' "$cmdline" | wc -c)" -lt 512
python3 -B "$mk/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel base/kernel --dtb base/dtb --ramdisk ramdisk.gz --cmdline "$cmdline" --output test-227.img
python3 -B "$mk/unpack_bootimg.py" --boot_img test-227.img --out after > "$dst/unpack.log"
cmp base/kernel after/kernel
cmp base/dtb after/dtb
cmp ramdisk.gz after/ramdisk
diff -u <(sed '/^ramdisk size:/d; s/lockdown,yama,loadpin,safesetid,//; /^command line args:/s/$/ androidboot.tb371fc_usb_adb=1/' before.header) \
    <(sed '/^ramdisk size:/d' "$dst/unpack.log")
(cd new; gzip -dc ../after/ramdisk | command cpio --quiet -idm --no-absolute-filenames)
cmp guard "new/$relative"
diff -qr --no-dereference --exclude=tb371fc-android-guard --exclude=dev old new
diff -u <(cd old; find dev -printf '%P %y %m %l\n' | LC_ALL=C sort) \
    <(cd new; find dev -printf '%P %y %m %l\n' | LC_ALL=C sort)
diff -u <(cd old; find dev \( -type b -o -type c \) -exec stat -c '%n %t:%T' {} + | LC_ALL=C sort) \
    <(cd new; find dev \( -type b -o -type c \) -exec stat -c '%n %t:%T' {} + | LC_ALL=C sort)
test "$(fdtget -tx after/dtb /soc@0/pinctrl@f100000 gpio-reserved-ranges)" = '1c 4'
test "$(fdtget -tx after/dtb /soc@0/pinctrl@f100000 wakeup-parent)" = "$(fdtget -tx base/dtb /soc@0/pinctrl@f100000 wakeup-parent)"
test "$(stat -c %s test-227.img)" -le 104857600
install -m0644 test-227.img "$dst"
(cd "$dst"; sha256sum test-227.img > SHA256SUMS; sha256sum -c SHA256SUMS; cat SHA256SUMS)
