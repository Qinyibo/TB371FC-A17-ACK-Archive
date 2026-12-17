#!/bin/bash
set -euo pipefail
dst=/mnt/d/capture/test-199-4.19-normal-boot-control
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
backup=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-20/new-chat-6/outputs/tb371fc-overnight-20261128/run-a-001/recovery-original.img
stock=/mnt/d/TB371FC-release/.patch_cache_v142/boot_a-kb53-ksu33055.img
tools=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
work=$(mktemp -d /var/tmp/tb371fc-199-normal-control.XXXXXX)
cd "$work"
printf '%s  %s\n' 2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7 "$backup" \
  6f77311bff0f41c2e07e0d377c55c9601f8f3c805813dc2f755a1f2a106d089e "$stock" | sha256sum -c -
python3 -B "$tools/unpack_bootimg.py" --boot_img "$backup" --out original > "$dst/recovery-header.txt"
python3 -B "$tools/unpack_bootimg.py" --boot_img "$stock" --out normal > "$dst/stock-header.txt"
cmdline=$(sed -n 's/^command line args: //p' "$dst/stock-header.txt")
test -n "$cmdline"
test "$(sed -n 's/^additional command line args: //p' "$dst/stock-header.txt")" = ''
python3 -B "$tools/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 11.0.0 --os_patch_level 2024-02 \
    --kernel normal/kernel --dtb normal/dtb --ramdisk original/ramdisk \
    --cmdline "$cmdline androidboot.tb371fc_boot_probe=199" --output control.img
python3 -B "$tools/unpack_bootimg.py" --boot_img control.img --out readback > "$dst/unpack.log"
cmp readback/kernel normal/kernel
cmp readback/dtb normal/dtb
cmp readback/ramdisk original/ramdisk
grep -qw 'androidboot.tb371fc_boot_probe=199' "$dst/unpack.log"
test "$(stat -c %s control.img)" -le 100663296
install -m 0644 control.img "$dst/control.img"
(cd "$dst"; sha256sum control.img > SHA256SUMS)
python3 -B "$repo/scripts/inspect-boot-v2.py" "$dst/control.img" > "$dst/inspect.json"
