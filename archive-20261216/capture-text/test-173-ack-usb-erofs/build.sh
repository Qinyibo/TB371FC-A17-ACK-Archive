#!/bin/bash
set -euo pipefail
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
base=/var/tmp/tb371fc-ack-usb-only.MQGf90
old=$base/stage1-usb/payload
build=/var/tmp/ack-61865-build/out
stock=/var/tmp/tb371fc-overnight-20261128
mkbootimg=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
sysroot=/var/tmp/tb371fc-r108-kexec-recovery/arm64-kexec-tools/sysroot
host=/mnt/d/capture/test-173-ack-usb-erofs
new=$(mktemp -d /var/tmp/tb371fc-ack-usb-erofs.XXXXXX)
printf 'work=%s\n' "$new"
(cd "$old"; sha256sum -c SHA256SUMS)
test "$(sha256sum "$base/tb371fc-android16-firststage.img" | cut -d ' ' -f 1)" = f9bab6c978b52a0e53ac2bd118c061201f11815ff640fb2828d45de93263d1d9
mkdir "$new/payload"
cp "$old/"{Image,cmdline,initramfs.cpio.gz} "$new/payload/"
cp /var/tmp/tb371fc-ack-wifi-gauge.qsyFmH/with-gauge/payload/memory-audit.json "$new/payload/"
bash "$repo/tools/ack-workflow/set-android-system-erofs.sh" "$old/board.dtb" "$new/payload/board.dtb"
dtc -q -I dtb -O dts "$old/board.dtb" > "$new/before.dts"
dtc -q -I dtb -O dts "$new/payload/board.dtb" > "$new/after.dts"
diff -u "$new/before.dts" "$new/after.dts" > "$new/dtb.diff" || test "$?" = 1
cat "$new/dtb.diff"
test "$(grep -Ec '^[+-][^+-]' "$new/dtb.diff")" -eq 4
test "$(fdtget -tx "$new/payload/board.dtb" /soc@0/pinctrl@f100000 gpio-reserved-ranges)" = '1c 4'
test "$(fdtget -tx "$new/payload/board.dtb" /soc@0/pinctrl@f100000 wakeup-parent)" = "$(fdtget -tx "$old/board.dtb" /soc@0/pinctrl@f100000 wakeup-parent)"
(cd "$new/payload"; sha256sum Image board.dtb initramfs.cpio.gz cmdline > SHA256SUMS)
TB371FC_SOURCE_DISPLAY=tianma bash "$repo/scripts/build-tb371fc-r108-recovery-load-check.sh" --source-handoff \
  --reboot-helper "$base/stage1-usb/bin/tb371fc-reboot" \
  "$base/unpacked/kernel" "$stock/recovery-backup.img" "$stock/probe-base/s1/bin/busybox" \
  "$build/usr/gen_init_cpio" "$mkbootimg" "$sysroot" "$new/payload" \
  "$new/tb371fc-android16-firststage.img" > "$new/pack.log" 2>&1 || { tail -30 "$new/pack.log"; exit 1; }
python3 -B "$mkbootimg/unpack_bootimg.py" --boot_img "$new/tb371fc-android16-firststage.img" \
  --out "$new/unpacked" > "$new/unpack.log"
grep -F 'boot image header version: 2' "$new/unpack.log"
for f in kernel dtb recovery_dtbo; do cmp "$new/unpacked/$f" "$base/unpacked/$f"; done
mkdir "$new/stage1"
(cd "$new/stage1"; gzip -dc "$new/unpacked/ramdisk" |
    cpio --quiet -idm --no-absolute-filenames 'payload/*' init bin/tb371fc-reboot)
(cd "$new/stage1/payload"; sha256sum -c SHA256SUMS)
cmp "$new/stage1/payload/SHA256SUMS" "$new/payload/SHA256SUMS"
cmp "$new/stage1/bin/tb371fc-reboot" "$base/stage1-usb/bin/tb371fc-reboot"
grep -F '(/bin/busybox sleep 140; /bin/tb371fc-reboot; /bin/busybox reboot -f) &' "$new/stage1/init"
test "$(stat -c %s "$new/tb371fc-android16-firststage.img")" -le 104857600
cp "$new/"{tb371fc-android16-firststage.img,dtb.diff} "$new/payload/SHA256SUMS" "$host/"
(cd "$host"; sha256sum tb371fc-android16-firststage.img | tee recovery.sha256)