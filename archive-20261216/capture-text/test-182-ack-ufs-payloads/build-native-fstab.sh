#!/bin/bash
set -euo pipefail
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
src=/var/tmp/tb371fc-ack-dsi-150s.DcU43w/stage1/payload/board.dtb
work=$(mktemp -d /var/tmp/tb371fc-ufs-fstab.XXXXXX)
host=/mnt/d/capture/test-182-ack-ufs-payloads
bash "$repo/tools/ack-workflow/set-ufs-first-stage-fstab.sh" "$src" "$work/out"
for alias in system vendor; do
    target=/firmware/android/fstab/$alias
    for item in dev type mnt_flags fsmgr_flags; do
        printf '%s/%s=' "$alias" "$item"
        fdtget -ts "$work/out/board.dtb" "$target" "$item"
    done
done
target=/soc@0/pinctrl@f100000
for prop in gpio-reserved-ranges wakeup-parent; do
    test "$(fdtget -tx "$src" "$target" "$prop")" = "$(fdtget -tx "$work/out/board.dtb" "$target" "$prop")"
done
cp "$work/out/board.dtb" "$work/out/fstab.tb371fc" "$host/"
sha256sum "$host/board.dtb" "$host/fstab.tb371fc"

