#!/bin/bash
set -euo pipefail
src=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
dst=/mnt/d/capture/test-222-ack-fbe-quota
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=ack-native
out=$(mktemp -d /var/tmp/tb371fc-222-fbe-quota.XXXXXX)
printf '%s\n' "$out" > "$dst/kernel-out.txt"
base=/mnt/d/capture/test-184-ack-ufs-fbe/.config
(cd /mnt/d/capture/test-184-ack-ufs-fbe; grep '  .config$' SHA256SUMS | sha256sum -c -)
(cd "$out"; "$src/scripts/kconfig/merge_config.sh" -m -O "$out" "$base" "$repo/tools/ack-workflow/ufs-fbe.config")
make -C "$src" O="$out" ARCH=arm64 LLVM=1 LLVM_IAS=1 olddefconfig
"$src/scripts/diffconfig" "$base" "$out/.config" | tee "$dst/config.diff"
diff -u <(printf '%s\n' '+QUOTA_TREE y' 'QFMT_V2 n -> y') <(sort "$dst/config.diff")
cp -- "$out/.config" "$dst/.config"
make -C "$src" O="$out" ARCH=arm64 LLVM=1 LLVM_IAS=1 -j10 Image modules
cp "$out/arch/arm64/boot/Image" "$out/Module.symvers" "$dst/"
(cd "$dst"; sha256sum .config Image Module.symvers > SHA256SUMS; sha256sum -c SHA256SUMS)
