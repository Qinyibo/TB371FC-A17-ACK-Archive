#!/bin/bash
set -euo pipefail
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
old=/var/tmp/tb371fc-ack-usb-stream-sha.GIdIQI
stock=/var/tmp/tb371fc-overnight-20261128
build=/var/tmp/ack-61865-build/out
mkbootimg=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
sysroot=/var/tmp/tb371fc-r108-kexec-recovery/arm64-kexec-tools/sysroot
host=/mnt/d/capture/test-177-ack-dsi-150s
work=$(mktemp -d /var/tmp/tb371fc-ack-dsi-150s.XXXXXX)
printf 'work=%s\n' "$work"
test "$(sha256sum "$old/tb371fc-android16-firststage.img" | cut -d ' ' -f 1)" = 5887a1619133398f26360a82dbc24bd4d388595e9f4bcadbf62cfbfb40f0e628
stage=$old/stage1/payload
(cd "$stage"; sha256sum -c SHA256SUMS)
mkdir "$work/payload"
cp "$stage/"{Image,board.dtb,initramfs.cpio.gz} "$work/payload/"
cp "$old/payload/memory-audit.json" "$work/payload/"
python3 - "$stage/cmdline" "$work/payload/cmdline" <<'PY'
from pathlib import Path
import re
import sys
old = Path(sys.argv[1]).read_bytes()
new, count = re.subn(rb"(?<!\S)tb371fc_dsi_delay_ms=180000(?!\S)", b"tb371fc_dsi_delay_ms=150000", old)
if count != 1:
    sys.exit("Expected one DSI delay argument")
Path(sys.argv[2]).write_bytes(new)
PY
(cd "$work/payload"; sha256sum Image board.dtb initramfs.cpio.gz cmdline > SHA256SUMS)
TB371FC_SOURCE_DISPLAY=tianma bash "$repo/scripts/build-tb371fc-r108-recovery-load-check.sh" --source-handoff \
  --reboot-helper "$old/stage1/bin/tb371fc-reboot" \
  "$old/unpacked/kernel" "$stock/recovery-backup.img" "$stock/probe-base/s1/bin/busybox" \
  "$build/usr/gen_init_cpio" "$mkbootimg" "$sysroot" "$work/payload" \
  "$work/tb371fc-android16-firststage.img" > "$work/pack.log" 2>&1 || { tail -30 "$work/pack.log"; exit 1; }
python3 -B "$mkbootimg/unpack_bootimg.py" --boot_img "$work/tb371fc-android16-firststage.img" \
  --out "$work/unpacked" > "$work/unpack.log"
grep -F 'boot image header version: 2' "$work/unpack.log"
for f in kernel dtb recovery_dtbo; do cmp "$work/unpacked/$f" "$old/unpacked/$f"; done
mkdir "$work/stage1"
(cd "$work/stage1"; gzip -dc "$work/unpacked/ramdisk" |
    cpio --quiet -idm --no-absolute-filenames 'payload/*' init bin/tb371fc-reboot)
(cd "$work/stage1/payload"; sha256sum -c SHA256SUMS)
for f in Image board.dtb initramfs.cpio.gz; do cmp "$work/stage1/payload/$f" "$stage/$f"; done
cmp "$work/stage1/payload/cmdline" "$work/payload/cmdline"
cmp "$work/stage1/init" "$old/stage1/init"
cmp "$work/stage1/bin/tb371fc-reboot" "$old/stage1/bin/tb371fc-reboot"
test "$(fdtget -tx "$work/stage1/payload/board.dtb" /soc@0/pinctrl@f100000 gpio-reserved-ranges)" = '1c 4'
test "$(stat -c %s "$work/tb371fc-android16-firststage.img")" -le 104857600
cp "$work/tb371fc-android16-firststage.img" "$work/payload/SHA256SUMS" "$work/payload/cmdline" "$host/"
(cd "$host"; sha256sum tb371fc-android16-firststage.img | tee recovery.sha256)
