#!/bin/bash
set -euo pipefail
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
old=/var/tmp/tb371fc-ack-usb-data1g.Y3Qoz8
stage=$old/stage1/payload
build=/var/tmp/ack-61865-build/out
stock=/var/tmp/tb371fc-overnight-20261128
mkbootimg=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
sysroot=/var/tmp/tb371fc-r108-kexec-recovery/arm64-kexec-tools/sysroot
host=/mnt/d/capture/test-175b-ack-usb-stream-sha
work=$(mktemp -d /var/tmp/tb371fc-ack-usb-stream-sha.XXXXXX)
printf 'work=%s\n' "$work"
test "$(sha256sum "$old/tb371fc-android16-firststage.img" | cut -d ' ' -f 1)" = b4f3fadd91c8bff995dfbbf5586dfa85eb1de805f4820daef81ca7765b677f3a
(cd "$stage"; sha256sum -c SHA256SUMS)
mkdir "$work/"{payload,inputs}
(cd "$work/inputs"; gzip -dc "$stage/initramfs.cpio.gz" | cpio --quiet -idm --no-absolute-filenames init tb371fc-image-list)
cp "$work/inputs/init" "$work/base-init"
cp "$stage/"{Image,board.dtb,cmdline} "$work/payload/"
python3 - "$work" "$repo" <<'PY'
from pathlib import Path
import sys
work, repo = map(Path, sys.argv[1:])
init = work / "inputs/init"
routine = (repo / "tools/ack-workflow/stream-usb-system.sh").read_text().rstrip()
old_call = "stage_usb_image 0 3717 "
text = init.read_text()
assert text.count(old_call) == 1
before, after = text.split(old_call, 1)
init.write_text(before + routine + "\n\nstage_usb_system 0 3717 " + after)
PY
bash -n "$work/inputs/init"
diff -u "$work/base-init" "$work/inputs/init" > "$host/init.diff" || test "$?" = 1
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" "$stage/initramfs.cpio.gz" "$build/usr/gen_init_cpio" "$work/payload/initramfs.cpio.gz" \
    --replace "init=$work/inputs/init"
cp /var/tmp/tb371fc-ack-wifi-gauge.qsyFmH/with-gauge/payload/memory-audit.json "$work/payload/"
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
mkdir "$work/stage1" "$work/stage2"
(cd "$work/stage1"; gzip -dc "$work/unpacked/ramdisk" |
    cpio --quiet -idm --no-absolute-filenames 'payload/*' init bin/tb371fc-reboot)
(cd "$work/stage1/payload"; sha256sum -c SHA256SUMS)
for f in Image board.dtb cmdline; do cmp "$work/stage1/payload/$f" "$stage/$f"; done
cmp "$work/stage1/bin/tb371fc-reboot" "$old/stage1/bin/tb371fc-reboot"
grep -F '(/bin/busybox sleep 140; /bin/tb371fc-reboot; /bin/busybox reboot -f) &' "$work/stage1/init"
(cd "$work/stage2"; gzip -dc "$work/stage1/payload/initramfs.cpio.gz" | cpio --quiet -idm --no-absolute-filenames init tb371fc-image-list)
cmp "$work/stage2/init" "$work/inputs/init"
cmp "$work/stage2/tb371fc-image-list" "$work/inputs/tb371fc-image-list"
test "$(fdtget -tx "$work/stage1/payload/board.dtb" /soc@0/pinctrl@f100000 gpio-reserved-ranges)" = '1c 4'
test "$(stat -c %s "$work/tb371fc-android16-firststage.img")" -le 104857600
cp "$work/tb371fc-android16-firststage.img" "$work/payload/SHA256SUMS" "$host/"
(cd "$host"; sha256sum tb371fc-android16-firststage.img | tee recovery.sha256)
