#!/usr/bin/env bash
set -euo pipefail

project=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)
baseline=$(realpath "${1:?supply an existing build-csd-cloud.sh directory}")
result=${2:?supply a new output directory}
source=$baseline/source
out=$baseline/out
patch_file=$project/patches/archive/2026-11-30/configfs-android-udc-none.patch
nbd=${TB371FC_BUILTIN_NBD:-0}

(cd "$out"; sha256sum -c android-image.sha256)
grep -Fx 'CONFIG_USB_CONFIGFS=y' "$out/.config"
git -C "$source" apply --check --unidiff-zero "$patch_file"
mkdir "$result"
result=$(realpath "$result")
cp "$out/.config" "$result/baseline.config"
cp "$out/arch/arm64/boot/Image" "$result/baseline.Image"
if [ "$nbd" = 1 ]; then
    cp -a --reflink=auto "$out" "$result/out"
    out=$result/out
    "$source/scripts/config" --file "$out/.config" -e BLK_DEV_NBD
fi

# The cache is private to this build. Keep its baseline source and Image usable.
restore_baseline() {
    local status=$?
    trap - EXIT
    git -C "$source" apply --reverse --unidiff-zero "$patch_file" || status=1
    cp "$result/baseline.Image" "$out/arch/arm64/boot/Image" || status=1
    exit "$status"
}
git -C "$source" apply --unidiff-zero "$patch_file"
trap restore_baseline EXIT
export ARCH=arm64 LLVM=/usr/lib/llvm-21/bin/ LOCALVERSION=''
export PATH=/usr/lib/llvm-21/bin:$PATH
export KBUILD_BUILD_TIMESTAMP='2026-11-28 00:00:00 UTC'
export KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=build
make -C "$source" O="$out" -j"${TB371FC_BUILD_JOBS:-40}" Image
if [ "$nbd" = 1 ]; then
    diff -u <(sed 's/^CONFIG_BLK_DEV_NBD=m$/CONFIG_BLK_DEV_NBD=y/' "$result/baseline.config") "$out/.config"
else
    cmp "$result/baseline.config" "$out/.config"
fi
cp "$out/.config" "$result/kernel.config"
cp "$out/arch/arm64/boot/Image" "$result/Image"
(cd "$result"; sha256sum kernel.config Image > kernel.sha256)
