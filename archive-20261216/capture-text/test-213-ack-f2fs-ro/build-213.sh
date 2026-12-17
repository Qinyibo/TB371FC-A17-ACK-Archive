#!/bin/bash
set -euo pipefail
dst=/mnt/d/capture/test-213-ack-f2fs-ro
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
previous=/mnt/d/capture/test-212-ack-metadata-ro/test-212.img
fbe=/mnt/d/capture/test-184-ack-ufs-fbe/Image
tools=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
work=$(mktemp -d /var/tmp/tb371fc-213.XXXXXX)
cd "$work"
printf '%s  %s\n' 62cd5e1dfcc4d275ec425c17febe6230d51c13326e5359b6f5ef2b3e9160eb52 "$previous" \
    539da87e9cf099c811ae2b224475c2ab0313296aa51b72e434f1d4e2ef675816 "$fbe" | sha256sum -c -
python3 -B "$tools/unpack_bootimg.py" --boot_img "$previous" --out base > base.header
test "$(stat -c %s "$fbe")" = "$(stat -c %s base/kernel)"
cmdline=$(sed -n 's/^command line args: //p' base.header)
python3 -B "$tools/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel "$fbe" --dtb base/dtb --ramdisk base/ramdisk --cmdline "$cmdline" --output test-213.img
python3 -B "$tools/unpack_bootimg.py" --boot_img test-213.img --out check > "$dst/unpack.log"
cmp check/kernel "$fbe"
cmp check/dtb base/dtb
cmp check/ramdisk base/ramdisk
cmp base.header "$dst/unpack.log"
test "$(stat -c %s test-213.img)" = "$(stat -c %s "$previous")"
install -m0644 test-213.img "$dst/test-213.img"
(cd "$dst"; sha256sum test-213.img > SHA256SUMS; sha256sum -c SHA256SUMS)
cat "$dst/SHA256SUMS"
