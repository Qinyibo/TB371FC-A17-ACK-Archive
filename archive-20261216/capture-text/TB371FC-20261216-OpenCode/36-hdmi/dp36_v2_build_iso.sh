#!/bin/bash
set -euo pipefail
CLEAN=/mnt/aosp17/tb371fc-p0-clock-1215/align01/clean
ISO=/mnt/aosp17/tb371fc-p0-clock-1215/dp36-v2-iso-1216
MNT=$ISO/mnt
CAP=/mnt/d/capture/TB371FC-20261216-OpenCode/36-hdmi
PATCH=$CAP/dp-ctrl-retrain-rollback-v2.patch
export PATH=/mnt/aosp17/aosp17-qpr2-work/prebuilts/clang/host/linux-x86/clang-r596125/bin:$PATH

ORIG_SHA=$(sha256sum "$CLEAN/src/drivers/gpu/drm/msm/dp/dp_ctrl.c" | cut -d' ' -f1)
ORIG_OBJ=$(sha256sum "$CLEAN/out/drivers/gpu/drm/msm/dp/dp_ctrl.o" 2>/dev/null | cut -d' ' -f1 || true)
echo "ORIG_SRC_SHA=$ORIG_SHA"
echo "ORIG_OBJ_SHA=$ORIG_OBJ"

umount -l "$MNT" 2>/dev/null || true
rm -rf "$ISO"
mkdir -p "$ISO/upper" "$ISO/work" "$MNT"
mount -t overlay overlay -o "lowerdir=$CLEAN,upperdir=$ISO/upper,workdir=$ISO/work" "$MNT"
cleanup() { umount "$MNT" 2>/dev/null || umount -l "$MNT" 2>/dev/null || true; }
trap cleanup EXIT
test "$(findmnt -n -o FSTYPE -T "$MNT")" = overlay
echo "=== PATCH DRY RUN"
patch --batch --forward --fuzz=0 --dry-run -p1 -d "$MNT/src" < "$PATCH"
echo "=== PATCH APPLY"
patch --batch --forward --fuzz=0 -p1 -d "$MNT/src" < "$PATCH"
cmp "$MNT/src/drivers/gpu/drm/msm/dp/dp_ctrl.c" "$CAP/dp_ctrl.c.v2"
echo "PATCHED_MATCHES_V2=yes"
sha256sum "$MNT/src/drivers/gpu/drm/msm/dp/dp_ctrl.c"

echo "=== DP_CTRL BUILD"
cd "$MNT"
make -C src O="$MNT/out" -j8 ARCH=arm64 LLVM=1 \
  KBUILD_BUILD_TIMESTAMP="Fri Dec 11 12:34:53 CST 2026" KBUILD_BUILD_VERSION=4 KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=builder \
  SOURCE_DATE_EPOCH=1796963693 \
  KAFLAGS="-fdebug-prefix-map=$MNT/=/tb371fc/" \
  PAHOLE_FLAGS="--btf_gen_floats -j1" \
  "CC_COMPAT=clang --target=arm-linux-gnueabi -fdebug-prefix-map=$MNT/=/tb371fc/" \
  KCFLAGS="-Werror -fdebug-prefix-map=$MNT/=/tb371fc/" \
  drivers/gpu/drm/msm/dp/dp_ctrl.o > "$CAP/build-dp-v2-iso.log" 2>&1 || { tail -100 "$CAP/build-dp-v2-iso.log"; exit 1; }
tail -30 "$CAP/build-dp-v2-iso.log"
echo "=== ARTIFACTS"
ls -l "$ISO/upper/out/drivers/gpu/drm/msm/dp/dp_ctrl.o"
sha256sum "$ISO/upper/out/drivers/gpu/drm/msm/dp/dp_ctrl.o" | tee "$CAP/built-dp-v2-ctrl-obj.sha256"
cp "$ISO/upper/out/drivers/gpu/drm/msm/dp/dp_ctrl.o" "$CAP/dp_ctrl.o.v2.candidate"
cp "$ISO/upper/src/drivers/gpu/drm/msm/dp/dp_ctrl.c" "$CAP/dp_ctrl.c.v2.candidate"
echo "=== ORIGINAL UNCHANGED CHECK"
NEW_ORIG_SHA=$(sha256sum "$CLEAN/src/drivers/gpu/drm/msm/dp/dp_ctrl.c" | cut -d' ' -f1)
NEW_ORIG_OBJ=$(sha256sum "$CLEAN/out/drivers/gpu/drm/msm/dp/dp_ctrl.o" 2>/dev/null | cut -d' ' -f1 || true)
echo "ORIG_SRC_UNCHANGED=$([ "$ORIG_SHA" = "$NEW_ORIG_SHA" ] && echo yes || echo NO)"
echo "ORIG_OBJ_UNCHANGED=$([ "$ORIG_OBJ" = "$NEW_ORIG_OBJ" ] && echo yes || echo NO)"
test "$ORIG_SHA" = "$NEW_ORIG_SHA"
test "$ORIG_OBJ" = "$NEW_ORIG_OBJ"
