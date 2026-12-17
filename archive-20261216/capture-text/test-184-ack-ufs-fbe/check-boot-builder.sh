#!/bin/bash
set -euo pipefail
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
dst=/mnt/d/capture/test-184-ack-ufs-fbe
src=/mnt/d/capture/test-182-ack-ufs-payloads
mkbootimg=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
scratch=$(mktemp -d /var/tmp/tb371fc-android-boot-check.XXXXXX)
trap 'rm -rf -- "$scratch"' EXIT
bash "$repo/tools/ack-workflow/build-ufs-android-boot.sh" /var/tmp/ack-61865-build/out \
    "$dst/aosp-android16-init-first-stage" "$src/fstab.tb371fc" "$src/board.dtb" \
    "$dst/native-cmdline" "$mkbootimg" "$scratch/candidate"
