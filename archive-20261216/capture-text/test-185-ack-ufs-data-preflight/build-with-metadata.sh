#!/bin/bash
set -euo pipefail
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
dst=/mnt/d/capture/test-185-ack-ufs-data-preflight
seed=/mnt/d/capture/test-184-ack-ufs-fbe
source=/var/tmp/tb371fc-ack-dsi-150s.DcU43w/stage1/payload/board.dtb
build=/var/tmp/tb371fc-ack-ufs-fbe.JCvGna
mkbootimg=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
(cd "$seed"; sha256sum -c SHA256SUMS; sha256sum -c ramdisk.sha256)
bash "$repo/tools/ack-workflow/set-ufs-first-stage-fstab.sh" "$source" \
    "$dst/first-stage" "$dst/native.fstab.qcom"
bash "$repo/tools/ack-workflow/build-ufs-android-boot.sh" "$build" \
    "$seed/aosp-android16-init-first-stage" "$dst/first-stage/fstab.tb371fc" \
    "$dst/first-stage/board.dtb" "$seed/native-cmdline" "$mkbootimg" "$dst/native-boot"
python3 -B "$repo/scripts/inspect-boot-v2.py" \
    "$dst/native-boot/boot.img" > "$dst/native-boot/inspect.json"
fdtget -ts "$dst/first-stage/board.dtb" /firmware/android/fstab/metadata dev
fdtget -ts "$dst/first-stage/board.dtb" /firmware/android/fstab/metadata fsmgr_flags
