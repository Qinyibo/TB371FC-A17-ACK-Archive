#!/bin/bash
set -euo pipefail
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
base=/var/tmp/tb371fc-ack-usb-only.MQGf90
out=$(mktemp -d /var/tmp/tb371fc-erofs-toolcheck.XXXXXX)
bash -n "$repo/tools/ack-workflow/set-android-system-erofs.sh"
bash "$repo/tools/ack-workflow/set-android-system-erofs.sh" "$base/stage1-usb/payload/board.dtb" "$out/board.dtb"
cmp "$out/board.dtb" /var/tmp/tb371fc-ack-usb-erofs.1JmPaL/stage1/payload/board.dtb
if bash "$repo/tools/ack-workflow/set-android-system-erofs.sh" "$out/board.dtb" "$out/rejected.dtb"; then
    echo 'Unexpected success when the input already had EROFS' >&2
    exit 1
fi
test ! -e "$out/rejected.dtb"
python3 -B "$repo/tools/ack-workflow/prepare-usb-only-boot.py" --help | grep -- --board-dtb
echo 'PASS: deterministic DTB output and rejection of an unexpected base'