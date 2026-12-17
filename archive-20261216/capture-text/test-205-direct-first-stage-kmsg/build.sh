#!/bin/bash
set -euo pipefail
dst=/mnt/d/capture/test-205-direct-first-stage-kmsg
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
seed=/mnt/d/capture/test-204-direct-ack-native-init
tools=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
work=$(mktemp -d /var/tmp/tb371fc-205-kmsg.XXXXXX)
cd "$work"
(cd "$seed"; sha256sum -c SHA256SUMS)
python3 -B "$tools/unpack_bootimg.py" --boot_img "$seed/test-204.img" --out seed > seed.header
cmdline=$(sed -n 's/^command line args: //p' seed.header)
test -z "$(sed -n 's/^additional command line args: //p' seed.header)"
cmdline="$cmdline printk.devkmsg=on"
test "${#cmdline}" -le 511
python3 -B "$tools/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel seed/kernel --dtb seed/dtb --ramdisk seed/ramdisk \
    --cmdline "$cmdline" --output test-205.img
python3 -B "$tools/unpack_bootimg.py" --boot_img test-205.img --out readback > "$dst/unpack.log"
test "$(sed -n 's/^command line args: //p' "$dst/unpack.log")" = "$cmdline"
test -z "$(sed -n 's/^additional command line args: //p' "$dst/unpack.log")"
for section in kernel dtb ramdisk; do cmp "seed/$section" "readback/$section"; done
install -m0644 test-205.img "$dst/test-205.img"
(cd "$dst"; sha256sum test-205.img > SHA256SUMS)
python3 -B "$repo/scripts/inspect-boot-v2.py" "$dst/test-205.img" > "$dst/inspect.json"
