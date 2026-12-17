#!/usr/bin/env bash
set -euo pipefail
base=/hy-tmp/tb371fc-migration
old=$base/runs/tianma-device01-73193d6
prior=$base/runs/recovery-package-20261128
run=$base/runs/android16-firststage-device01-73193d6
sysroot=$base/tool-cache/noble-arm64-r108/sysroot
mkbootimg=$base/tool-cache/mkbootimg-167f905b0c2bf311fedb039e8b30840176750ae8/repo-github-mirror
kernel=$run/out/arch/arm64/boot/Image
board=$old/recovery/payload/board.dtb
payload=$run/payload-test-005
verify="$old/project/scripts/verify-tb371fc-linux618-source.py"
sha256sum -c "$run/build.sha256" >&2
(cd "$run/stage2-test-005"; sha256sum -c SHA256SUMS) >&2
python3 "$verify" "$kernel" "$board" "$old/linux/memory-audit.json" --display tianma >&2
mkdir "$payload" "$run/transfer-test-005"
ln "$kernel" "$payload/Image"
ln "$board" "$payload/board.dtb"
ln "$run/stage2-test-005/initramfs.cpio.gz" "$payload/initramfs.cpio.gz"
cp "$old/linux/memory-audit.json" "$payload/memory-audit.json"
printf '%s\n' 'console=ttyMSM0,115200n8 rdinit=/init loglevel=7 raid=noautodetect clk_ignore_unused panic=10 enforcing=0 lsm=landlock,lockdown,yama,loadpin,safesetid,selinux,ipe,bpf tb371fc.pon-bootloader=1 androidboot.hardware=tb371fc androidboot.fstab_suffix=tb371fc androidboot.slot_suffix=_a' > "$payload/cmdline"
(cd "$payload"; sha256sum Image board.dtb initramfs.cpio.gz cmdline > SHA256SUMS)
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0="$mkbootimg"
export TB371FC_STAGE1_CAPTURE=0 TB371FC_SOURCE_DISPLAY=tianma
packer="$old/project/scripts/build-tb371fc-r108-recovery-load-check.sh"
image="$run/transfer-test-005/tb371fc-android16-firststage.img"
bash "$packer" --source-handoff --reboot-helper "$old/linux/tb371fc-reboot" \
    "$old/recovery/pinned-v37/kernel" "$prior/input/recovery-a-full-rollback.img" \
    "$sysroot/usr/bin/busybox" "$old/linux/out/usr/gen_init_cpio" "$mkbootimg" "$sysroot" "$payload" "$image" \
    > "$run/package-test-005.log" 2>&1 || { tail -45 "$run/package-test-005.log" >&2; exit 1; }
python3 "$old/project/scripts/extract-tb371fc-qemu-inputs.py" "$image" "$run/readback-test-005" >> "$run/package-test-005.log"
for name in Image board.dtb initramfs.cpio.gz cmdline; do
    cmp "$payload/$name" "$run/readback-test-005/$name"
done
(cd "$run/transfer-test-005"; sha256sum tb371fc-android16-firststage.img > recovery.sha256)
cp "$payload/SHA256SUMS" "$run/transfer-test-005/stage2.sha256"
cp "$run/stage2-test-005/SHA256SUMS" "$run/transfer-test-005/initramfs.sha256"
cp "$run/out/.config" "$run/build.sha256" "$run/package-test-005.log" "$run/inputs/source.properties" "$run/transfer-test-005/"
tar -C "$run/transfer-test-005" -cf - . | gzip -1
