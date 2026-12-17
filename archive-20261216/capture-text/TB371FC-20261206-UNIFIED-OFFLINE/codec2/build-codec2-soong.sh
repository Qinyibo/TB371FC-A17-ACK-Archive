#!/usr/bin/env bash
# Reproducible AOSP 16 (LineageOS 23 / SDK 36) v4l2_codec2 rebuild script for TB371FC
# DO NOT substitute unpatched Raspberry Pi prebuilts or Android 15 NDK builds.
set -euo pipefail

: "${AOSP16_ROOT:?Set AOSP16_ROOT to your synced Android 16 / LineageOS 23 build tree}"
CODEC2_PINNED_COMMIT="eb594b7f46997c7d5f3fe8bf36011b507b0746dc"
PATCH_FILE="${PATCH_FILE:-$(cd "$(dirname "$0")" && pwd)/codec2-tb371fc-pinned-rebuild.patch}"
OUT_STAGE="${OUT_STAGE:-$(cd "$(dirname "$0")" && pwd)/out}"

test -s "$PATCH_FILE"
C2_DIR="$AOSP16_ROOT/external/v4l2_codec2"
test -d "$C2_DIR/.git"

CURRENT_HEAD="$(git -C "$C2_DIR" rev-parse HEAD)"
if [ "$CURRENT_HEAD" != "$CODEC2_PINNED_COMMIT" ]; then
  echo "ERROR: $C2_DIR is at $CURRENT_HEAD, expected pinned $CODEC2_PINNED_COMMIT" >&2
  exit 1
fi

git -C "$C2_DIR" apply --check "$PATCH_FILE"
git -C "$C2_DIR" apply "$PATCH_FILE"

set +u
source "$AOSP16_ROOT/build/envsetup.sh"
lunch "${LUNCH_TARGET:-lineage_gsi_arm64-ap4a-userdebug}"
set -u

m android.hardware.media.c2-service-v4l2 \
  libv4l2_codec2_common \
  libv4l2_codec2_components

PRODUCT_OUT="${ANDROID_PRODUCT_OUT:?ANDROID_PRODUCT_OUT not set}"
mkdir -p "$OUT_STAGE/bin/hw" "$OUT_STAGE/lib64"
cp -a "$PRODUCT_OUT/vendor/bin/hw/android.hardware.media.c2-service-v4l2" "$OUT_STAGE/bin/hw/"
cp -a "$PRODUCT_OUT/vendor/lib64/libv4l2_codec2_common.so" "$OUT_STAGE/lib64/libv4l2_codec2_common-hevc.so"
cp -a "$PRODUCT_OUT/vendor/lib64/libv4l2_codec2_components.so" "$OUT_STAGE/lib64/libv4l2_codec2_components-fix4.so"

(cd "$OUT_STAGE" && sha256sum bin/hw/android.hardware.media.c2-service-v4l2 \
  lib64/libv4l2_codec2_common-hevc.so \
  lib64/libv4l2_codec2_components-fix4.so > SHA256SUMS && sha256sum -c SHA256SUMS)
echo "CODEC2_SOONG_REBUILD_OK=$OUT_STAGE"
