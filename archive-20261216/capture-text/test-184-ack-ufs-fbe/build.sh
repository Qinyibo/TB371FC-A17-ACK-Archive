#!/bin/bash
set -euo pipefail
out=/var/tmp/tb371fc-ack-ufs-fbe.JCvGna
src=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
base=/var/tmp/ack-61865-build/out
dst=/mnt/d/capture/test-184-ack-ufs-fbe
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=ack-native
cd "$dst"
exec > >(tee build.log) 2>&1
printf 'build-start=%s\n' "$(date -Iseconds)"
sha256sum "$base/.config" "$out/.config"
clang --version
"$src/scripts/diffconfig" "$base/.config" "$out/.config" | tee config.diff
test "$(wc -l < config.diff)" -eq 7
for option in MMC_CRYPTO SCSI_UFS_CRYPTO; do
    grep -Fx "+$option n" config.diff
done
for item in F2FS_FS_SECURITY BLK_INLINE_ENCRYPTION BLK_INLINE_ENCRYPTION_FALLBACK FS_ENCRYPTION_INLINE_CRYPT DM_DEFAULT_KEY; do
    grep -Fx "CONFIG_$item=y" "$out/.config"
done
make -C "$src" O="$out" ARCH=arm64 LLVM=1 LLVM_IAS=1 -j10 Image modules
cp "$out/arch/arm64/boot/Image" "$out/.config" "$out/Module.symvers" "$dst/"
file Image
sha256sum Image .config Module.symvers > SHA256SUMS
sha256sum -c SHA256SUMS
printf 'build-finish=%s\n' "$(date -Iseconds)"
