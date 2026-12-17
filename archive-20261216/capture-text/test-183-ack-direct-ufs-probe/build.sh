#!/bin/bash
set -euo pipefail
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
ref=/var/tmp/tb371fc-ack-ufs-readonly.pLDfZn
mkbootimg=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
gen=/var/tmp/ack-61865-build/out/usr/gen_init_cpio
host=/mnt/d/capture/test-183-ack-direct-ufs-probe
work=$(mktemp -d /var/tmp/tb371fc-ack-direct-ufs-probe.XXXXXX)
printf 'work=%s\n' "$work"
test "$(sha256sum "$ref/tb371fc-android16-firststage.img" | cut -d ' ' -f 1)" = f086f436e2e03071adfabecd4620f3652f7e03bcecf6a4e9f9a13f8d9fc8a814
stage=$ref/stage1/payload
(cd "$stage"; sha256sum -c SHA256SUMS)
python3 - "$ref/stage2/init" "$work/init" <<'PY'
from pathlib import Path
import sys
source, output = map(Path, sys.argv[1:])
init = source.read_text()
anchor = "bb=/bin/busybox\n"
assert init.count(anchor) == 1
timer = (
    '(/bin/busybox sleep 130; /bin/tb371fc-reboot; /bin/busybox reboot -f) &\n'
)
output.write_text(init.replace(anchor, anchor + timer, 1))
PY
sh -n "$work/init"
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" "$stage/initramfs.cpio.gz" "$gen" "$work/ramdisk.cpio.gz" --replace "init=$work/init"
args=$(cat "$stage/cmdline")
python3 -B "$mkbootimg/mkbootimg.py" \
  --header_version 2 --pagesize 4096 --base 0 \
  --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
  --tags_offset 0x100 --dtb_offset 0x1f00000 \
  --os_version 99.87.36 --os_patch_level 2099-12 \
  --cmdline "$args" \
  --kernel "$stage/Image" --ramdisk "$work/ramdisk.cpio.gz" --dtb "$stage/board.dtb" \
  --output "$work/tb371fc-direct-ufs-probe.img"
python3 -B "$mkbootimg/unpack_bootimg.py" --boot_img "$work/tb371fc-direct-ufs-probe.img" \
  --out "$work/unpacked" > "$work/unpack.log"
grep -F 'boot image header version: 2' "$work/unpack.log"
cmp "$stage/Image" "$work/unpacked/kernel"
cmp "$stage/board.dtb" "$work/unpacked/dtb"
cmp "$work/ramdisk.cpio.gz" "$work/unpacked/ramdisk"
test "$(stat -c '%s' "$work/tb371fc-direct-ufs-probe.img")" -le 104857600
python3 -B "$repo/scripts/inspect-boot-v2.py" "$work/tb371fc-direct-ufs-probe.img" > "$work/inspect.json"
cp "$work/tb371fc-direct-ufs-probe.img" "$work/unpack.log" "$work/inspect.json" "$host/"
(cd "$host"; sha256sum tb371fc-direct-ufs-probe.img | tee recovery.sha256)

