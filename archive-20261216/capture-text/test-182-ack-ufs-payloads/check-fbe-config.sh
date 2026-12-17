#!/bin/bash
set -euo pipefail
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
src=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
base=/var/tmp/ack-61865-build/out/.config
host=/mnt/d/capture/test-182-ack-ufs-payloads
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
work=$(mktemp -d /var/tmp/tb371fc-ack-ufs-fbe.XXXXXX)
cp "$base" "$work/.config"
for option in F2FS_FS_SECURITY BLK_INLINE_ENCRYPTION BLK_INLINE_ENCRYPTION_FALLBACK FS_ENCRYPTION_INLINE_CRYPT DM_DEFAULT_KEY; do
    "$src/scripts/config" --file "$work/.config" -e "$option"
done
make -s -C "$src" O="$work" ARCH=arm64 LLVM=1 LLVM_IAS=1 olddefconfig
grep -Fx -f <(grep '^CONFIG_' "$repo/tools/ack-workflow/ufs-fbe.config") "$work/.config" > "$host/fbe-setting-proof.txt"
test "$(wc -l < "$host/fbe-setting-proof.txt")" = 5
"$src/scripts/diffconfig" "$base" "$work/.config" | tee "$host/fbe-config.diff"
printf 'work=%s\n' "$work"

