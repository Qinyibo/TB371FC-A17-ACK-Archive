#!/bin/bash
set -euo pipefail
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
orig=/mnt/d/capture/test-183-ack-direct-ufs-probe
dst=/mnt/d/capture/test-190-ack-direct-ufs-probe
stage=/var/tmp/tb371fc-ack-ufs-readonly.pLDfZn/stage1/payload
tools=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
gen=/var/tmp/ack-61865-build/out/usr/gen_init_cpio
work=$(mktemp -d /var/tmp/tb371fc-190-ack-ufs.XXXXXX)
cd "$work"
(cd "$orig"; sha256sum -c recovery.sha256)
(cd "$stage"; sha256sum -c SHA256SUMS)
python3 -B "$tools/unpack_bootimg.py" --boot_img "$orig/tb371fc-direct-ufs-probe.img" --out baseline > baseline.header
mkdir extracted readback-files
(cd extracted; gzip -dc ../baseline/ramdisk | cpio --quiet -idm --no-absolute-filenames init bin/busybox)
python3 -B - <<'PY'
from pathlib import Path
p = Path("extracted/init")
source = p.read_text()
old = 'if "$bb" timeout -s KILL 60 "$bb" sh /bin/tb371fc-probe-ro-ufs; then'
new = 'if "$bb" timeout -s KILL 60 "$bb" sh /bin/tb371fc-probe-ro-ufs > /dev/kmsg 2>&1; then'
assert source.count(old) == 1
p.write_text(source.replace(old, new))
PY
probe="$repo/tools/ack-workflow/probe-ro-ufs.sh"
sh -n "$probe" extracted/init
if command -v qemu-aarch64 >/dev/null; then
    printf '7:0\n' | qemu-aarch64 extracted/bin/busybox sh -ec 'read -r number; test "$(printf "%x:%x" "${number%:*}" "${number#*:}")" = 7:0'
    qemu-aarch64 extracted/bin/busybox stat -c '%t:%T' /dev/null | grep -x '1:3'
fi
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" baseline/ramdisk "$gen" ramdisk.cpio.gz \
    --replace "init=extracted/init" --replace "bin/tb371fc-probe-ro-ufs=$probe"
python3 -B "$tools/mkbootimg.py" \
    --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 \
    --os_version 99.87.36 --os_patch_level 2099-12 \
    --cmdline "$(cat "$stage/cmdline")" --kernel baseline/kernel \
    --ramdisk ramdisk.cpio.gz --dtb baseline/dtb --output test-190.img
python3 -B "$tools/unpack_bootimg.py" --boot_img test-190.img --out readback > "$dst/unpack.log"
for part in kernel dtb; do cmp "baseline/$part" "readback/$part"; done
cmp readback/ramdisk ramdisk.cpio.gz
cmp <(grep -E '^(additional )?command line args|^recovery dtbo size' baseline.header) \
    <(grep -E '^(additional )?command line args|^recovery dtbo size' "$dst/unpack.log")
(cd readback-files; gzip -dc ../readback/ramdisk | cpio --quiet -idm --no-absolute-filenames init bin/tb371fc-probe-ro-ufs)
cmp "$probe" readback-files/bin/tb371fc-probe-ro-ufs
cmp extracted/init readback-files/init
test "$(stat -c %s test-190.img)" -le 104857600
install -m 0644 test-190.img "$dst/test-190.img"
(cd "$dst"; sha256sum test-190.img > SHA256SUMS)
python3 -B "$repo/scripts/inspect-boot-v2.py" "$dst/test-190.img" > "$dst/inspect.json" 
