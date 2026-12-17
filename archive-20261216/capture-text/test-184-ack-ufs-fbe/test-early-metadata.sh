#!/bin/bash
set -euo pipefail
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
src=/var/tmp/tb371fc-ack-dsi-150s.DcU43w/stage1/payload/board.dtb
work=$(mktemp -d /var/tmp/tb371fc-early-metadata-check.XXXXXX)
trap 'rm -rf -- "$work"' EXIT
script="$repo/tools/ack-workflow/set-ufs-first-stage-fstab.sh"
original=/mnt/d/capture/test-182-ack-ufs-payloads
bash "$script" "$src" "$work/legacy"
cmp "$original/board.dtb" "$work/legacy/board.dtb"
cmp "$original/fstab.tb371fc" "$work/legacy/fstab.tb371fc"
printf '/dev/block/by-name/metadata /metadata ext4 noatime,nosuid,nodev wait,first_stage_mount\n' > "$work/native"
bash "$script" "$src" "$work/new" "$work/native"
for prop in gpio-reserved-ranges wakeup-parent; do
    tlmm=/soc@0/pinctrl@f100000
    test "$(fdtget -tx "$src" "$tlmm" "$prop")" = "$(fdtget -tx "$work/new/board.dtb" "$tlmm" "$prop")"
done
printf 'Native first-stage fstab:\n'
cat "$work/new/fstab.tb371fc"
node=/firmware/android/fstab/metadata
printf 'Native metadata dev and flags:\n'
fdtget -ts "$work/new/board.dtb" "$node" dev
fdtget -ts "$work/new/board.dtb" "$node" fsmgr_flags
if bash "$script" "$src" "$work/rejected" /dev/null; then
    echo 'Must reject missing metadata entry' >&2
    exit 1
fi
test ! -e "$work/rejected"
printf 'Original 182 output unchanged; new /metadata and missing-row guard verified.\n'
