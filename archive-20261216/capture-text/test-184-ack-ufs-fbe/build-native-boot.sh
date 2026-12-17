#!/bin/bash
set -euo pipefail
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
dst=/mnt/d/capture/test-184-ack-ufs-fbe
src=/mnt/d/capture/test-182-ack-ufs-payloads
build=/var/tmp/tb371fc-ack-ufs-fbe.JCvGna
mkbootimg=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
cd "$dst"
sha256sum -c SHA256SUMS
cmp Image "$build/arch/arm64/boot/Image"
cmp .config "$build/.config"
cmp Module.symvers "$build/Module.symvers"
sha256sum -c ramdisk.sha256
bash "$repo/tools/ack-workflow/build-ufs-android-boot.sh" "$build" \
    "$dst/aosp-android16-init-first-stage" "$src/fstab.tb371fc" "$src/board.dtb" \
    "$dst/native-cmdline" "$mkbootimg" "$dst/native-boot"
python3 -B "$repo/scripts/inspect-boot-v2.py" "$dst/native-boot/boot.img" > "$dst/native-boot/inspect.json"
test "$(stat -c %s "$dst/native-boot/boot.img")" -le 100663296
install -m 0644 "$build/drivers/video/backlight/tb371fc-ktz8866.ko" "$dst/native-boot/"
install -m 0644 "$build/drivers/gpu/drm/panel/panel-novatek-nt36523.ko" "$dst/native-boot/"
(cd "$dst/native-boot"; sha256sum tb371fc-ktz8866.ko panel-novatek-nt36523.ko > modules.sha256)
