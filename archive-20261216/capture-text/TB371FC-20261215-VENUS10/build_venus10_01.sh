#!/usr/bin/env bash
set -euo pipefail

AOSP=/mnt/aosp17/aosp17-qpr2-work
CB=/var/tmp/tb371fc-power-1212a/unified-1213/board-1213
OUTVARS=$CB/out-vars
BIN=$OUTVARS/host/linux-x86/bin
N09=$CB/boot-source/native09
V4L2_ORIG=$N09/v4l2_codec2
REPO=/mnt/c/Users/<HOSTUSER>/.codex/worktrees/tb371fc-a17-batch3/TB371FC-Kernel-Evolution/aosp17
BASE=/mnt/d/capture/TB371FC-20261214-SMOOTH/vendor-smooth05.raw
FC=/mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/m5-enforcing86/fc86.txt
WORK=/mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/venus10_01
OUT=/mnt/d/capture/TB371FC-20261215-VENUS10/vendor-venus10-01.raw

rm -rf "$WORK"
mkdir -p "$WORK"/{hwc_patch,mgbm_patch,v4l2_patch,ovl_upper,ovl_work,orig,stage/vendor,check,bins}

# 1. Patch drm_hwcomposer (cursor dedup + GAMMA_LUT dedup + kDefault colorspace)
cp "$AOSP/external/drm_hwcomposer/drm/DrmDisplayPipeline.cpp" "$WORK/hwc_patch/DrmDisplayPipeline.cpp"
cp "$AOSP/external/drm_hwcomposer/drm/DrmAtomicStateManager.cpp" "$WORK/hwc_patch/DrmAtomicStateManager.cpp"
cp "$AOSP/external/drm_hwcomposer/compositor/CompositionPlanner.h" "$WORK/hwc_patch/CompositionPlanner.h"

# 2. Patch minigbm (enable linear DRM_FORMAT_P010 for SM8250)
cp "$AOSP/external/minigbm/msm.c" "$WORK/mgbm_patch/msm.c"

# 3. Patch v4l2_codec2 (P010 + YCBCR_P010 + HEVC Main 10)
cp -a "$V4L2_ORIG/." "$WORK/v4l2_patch/"

python3 - "$WORK" <<'PY'
import os, sys

w = sys.argv[1]

def patch_file(path, old, new):
    txt = open(path, "r", encoding="utf-8").read()
    assert old in txt, f"Target block not found in {path}"
    open(path, "w", encoding="utf-8", newline="\n").write(txt.replace(old, new, 1))

# --- drm_hwcomposer ---
patch_file(
    f"{w}/hwc_patch/DrmDisplayPipeline.cpp",
    '''        if (cursor) {
          ALOGW(
              "Encountered multiple cursor planes for CRTC %d. Ignoring "
              "plane %d",
              crtc->Get()->GetId(), plane->GetId());
        } else {''',
    '''        if (cursor) {
          static bool warned_multi_cursor = false;
          if (!warned_multi_cursor) {
            warned_multi_cursor = true;
            ALOGW(
                "Encountered multiple cursor planes for CRTC %d. Ignoring "
                "plane %d",
                crtc->Get()->GetId(), plane->GetId());
          }
        } else {'''
)

patch_file(
    f"{w}/hwc_patch/DrmAtomicStateManager.cpp",
    '''  if (!use_log_gamma && (!gamma_lut_prop || !lut_size.has_value())) {
    ALOGV("Missing optional GAMMA_LUT property");
    return true;
  }''',
    '''  if (!use_log_gamma && (!gamma_lut_prop || !lut_size.has_value())) {
    static bool warned_missing_gamma = false;
    if (!warned_missing_gamma) {
      warned_missing_gamma = true;
      ALOGV("Missing optional GAMMA_LUT property");
    }
    return true;
  }'''
)

patch_file(
    f"{w}/hwc_patch/CompositionPlanner.h",
    '''    const auto colorspace = get_colorspace(layers.front());
    return std::any_of(layers.begin() + 1, layers.end(),
                       [&](const auto& item) {
                         return get_colorspace(item) != colorspace;
                       });''',
    '''    using Cs = std::decay_t<decltype(get_colorspace(layers.front()))>;
    Cs ref = Cs::kDefault;
    for (const auto& item : layers) {
      const auto cs = get_colorspace(item);
      if (cs == Cs::kDefault) {
        continue;
      }
      if (ref == Cs::kDefault) {
        ref = cs;
      } else if (cs != ref) {
        return true;
      }
    }
    return false;'''
)

# --- minigbm ---
patch_file(
    f"{w}/mgbm_patch/msm.c",
    '''#ifdef SC_7280
\tdrv_modify_combination(drv, DRM_FORMAT_P010, &LINEAR_METADATA,
\t\t\t       BO_USE_SCANOUT | BO_USE_HW_VIDEO_ENCODER);
#endif''',
    '''\tdrv_modify_combination(drv, DRM_FORMAT_P010, &LINEAR_METADATA,
\t\t\t       BO_USE_SCANOUT | BO_USE_HW_VIDEO_DECODER | BO_USE_TEXTURE |
\t\t\t\t   BO_USE_HW_VIDEO_ENCODER);'''
)

# --- v4l2_codec2 ---
patch_file(
    f"{w}/v4l2_patch/common/include/v4l2_codec2/common/VideoTypes.h",
    '''    // NV12 is not defined at PixelFormat, follow the convention to use fourcc value.
    NV12 = 0x3231564e,
};''',
    '''    // NV12 is not defined at PixelFormat, follow the convention to use fourcc value.
    NV12 = 0x3231564e,
    YCBCR_P010 = 0x36,
};'''
)

patch_file(
    f"{w}/v4l2_patch/common/VideoTypes.cpp",
    '''    case HalPixelFormat::NV12:
        return "NV12";''',
    '''    case HalPixelFormat::NV12:
        return "NV12";
    case HalPixelFormat::YCBCR_P010:
        return "YCBCR_P010";'''
)

patch_file(
    f"{w}/v4l2_patch/common/include/v4l2_codec2/common/Fourcc.h",
    '''        NV12 = composeFourcc('N', 'V', '1', '2'),''',
    '''        NV12 = composeFourcc('N', 'V', '1', '2'),
        P010 = composeFourcc('P', '0', '1', '0'),'''
)

patch_file(
    f"{w}/v4l2_patch/common/Fourcc.cpp",
    '''    case NV12:
    case NV21:''',
    '''    case NV12:
    case P010:
    case NV21:'''
)

patch_file(
    f"{w}/v4l2_patch/common/Fourcc.cpp",
    '''    case NV12:
    case NM12:
        return VideoPixelFormat::NV12;''',
    '''    case NV12:
    case NM12:
    case P010:
        return VideoPixelFormat::NV12;'''
)

patch_file(
    f"{w}/v4l2_patch/common/Fourcc.cpp",
    '''    case YUYV:
    case NV12:
    case NV21:
        return Fourcc(mValue);''',
    '''    case YUYV:
    case NV12:
    case P010:
    case NV21:
        return Fourcc(mValue);'''
)

patch_file(
    f"{w}/v4l2_patch/common/Fourcc.cpp",
    '''    case YUYV:
    case NV12:
    case NV21:
        return false;''',
    '''    case YUYV:
    case NV12:
    case P010:
    case NV21:
        return false;'''
)

patch_file(
    f"{w}/v4l2_patch/components/DecodeInterface.cpp",
    '''        case VideoCodec::HEVC:
            profiles = {C2Config::PROFILE_HEVC_MAIN};
            break;''',
    '''        case VideoCodec::HEVC:
            profiles = {C2Config::PROFILE_HEVC_MAIN, C2Config::PROFILE_HEVC_MAIN_10};
            break;'''
)

patch_file(
    f"{w}/v4l2_patch/v4l2/include/v4l2_codec2/v4l2/V4L2Decoder.h",
    '''        Fourcc::NV12, Fourcc::NV21, Fourcc::NM12, Fourcc::NM21,''',
    '''        Fourcc::P010, Fourcc::NV12, Fourcc::NV21, Fourcc::NM12, Fourcc::NM21,'''
)

patch_file(
    f"{w}/v4l2_patch/v4l2/V4L2Decoder.cpp",
    '''    // Always use flexible pixel 420 format YCBCR_420_888 in Android.
    mVideoFramePool = mGetPoolCb.Run(mCodedSize, HalPixelFormat::YCBCR_420_888,
                                     mOutputQueue->allocatedBuffersCount());''',
    '''    HalPixelFormat halFmt = HalPixelFormat::YCBCR_420_888;
    if (const auto capFmt = getFormatInfo();
        capFmt && capFmt->fmt.pix_mp.pixelformat == Fourcc::P010) {
        halFmt = HalPixelFormat::YCBCR_P010;
    }
    mVideoFramePool = mGetPoolCb.Run(mCodedSize, halFmt,
                                     mOutputQueue->allocatedBuffersCount());'''
)

patch_file(
    f"{w}/v4l2_patch/v4l2/V4L2Decoder.cpp",
    '''bool V4L2Decoder::setupOutputFormat(const ui::Size& size) {
    for (const uint32_t& pixfmt :
         mDevice->enumerateSupportedPixelformats(V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE)) {''',
    '''bool V4L2Decoder::setupOutputFormat(const ui::Size& size) {
    // Prefer driver-selected default format (e.g. P010 for 10-bit HEVC streams).
    if (const auto defFmt = getFormatInfo()) {
        const uint32_t defPix = defFmt->fmt.pix_mp.pixelformat;
        if (std::find(kSupportedOutputFourccs.begin(), kSupportedOutputFourccs.end(), defPix) !=
            kSupportedOutputFourccs.end()) {
            if (mOutputQueue->setFormat(defPix, size, 0) != std::nullopt) {
                ALOGI("Selected driver default output format: %s", fourccToString(defPix).c_str());
                return true;
            }
        }
    }
    for (const uint32_t& pixfmt :
         mDevice->enumerateSupportedPixelformats(V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE)) {'''
)
PY

# Export clean patches to repo
{
    diff -u --label a/drm/DrmDisplayPipeline.cpp --label b/drm/DrmDisplayPipeline.cpp \
        "$AOSP/external/drm_hwcomposer/drm/DrmDisplayPipeline.cpp" "$WORK/hwc_patch/DrmDisplayPipeline.cpp" || true
    diff -u --label a/drm/DrmAtomicStateManager.cpp --label b/drm/DrmAtomicStateManager.cpp \
        "$AOSP/external/drm_hwcomposer/drm/DrmAtomicStateManager.cpp" "$WORK/hwc_patch/DrmAtomicStateManager.cpp" || true
    diff -u --label a/compositor/CompositionPlanner.h --label b/compositor/CompositionPlanner.h \
        "$AOSP/external/drm_hwcomposer/compositor/CompositionPlanner.h" "$WORK/hwc_patch/CompositionPlanner.h" || true
} > "$REPO/patches/drm_hwcomposer-0001-dedup-cursor-and-ignore-default-colorspace.patch"

{
    diff -u --label a/msm.c --label b/msm.c \
        "$AOSP/external/minigbm/msm.c" "$WORK/mgbm_patch/msm.c" || true
} > "$REPO/patches/minigbm-0001-sm8250-p010-linear.patch"

{
    for rel in \
        common/include/v4l2_codec2/common/VideoTypes.h \
        common/VideoTypes.cpp \
        common/include/v4l2_codec2/common/Fourcc.h \
        common/Fourcc.cpp \
        components/DecodeInterface.cpp \
        v4l2/include/v4l2_codec2/v4l2/V4L2Decoder.h \
        v4l2/V4L2Decoder.cpp; do
        diff -u --label "a/$rel" --label "b/$rel" "$V4L2_ORIG/$rel" "$WORK/v4l2_patch/$rel" || true
    done
} > "$REPO/patches/v4l2_codec2-0001-p010-and-hevc-main10.patch"

echo "PATCHES_EXPORTED: OK"

# 4. Incremental ninja -j4 build of all 8 targets in isolated mount namespace
export AOSP CB OUTVARS WORK
unshare --mount --propagation private bash -se <<'NINJA_BUILD'
set -euo pipefail
cd "$CB/native"
for dir in .repo */; do
    case "$dir" in out/|vendor/) continue;; esac
    mount --bind "$AOSP/$dir" "$dir"
    mount -o remount,bind,ro "$dir"
done
mount --bind "$WORK/hwc_patch/DrmDisplayPipeline.cpp" external/drm_hwcomposer/drm/DrmDisplayPipeline.cpp
mount --bind "$WORK/hwc_patch/DrmAtomicStateManager.cpp" external/drm_hwcomposer/drm/DrmAtomicStateManager.cpp
mount --bind "$WORK/hwc_patch/CompositionPlanner.h" external/drm_hwcomposer/compositor/CompositionPlanner.h
mount --bind "$WORK/mgbm_patch/msm.c" external/minigbm/msm.c
mount --bind "$WORK/v4l2_patch" external/v4l2_codec2
mount -t overlay overlay -o "lowerdir=$OUTVARS,upperdir=$WORK/ovl_upper,workdir=$WORK/ovl_work" out

TARGETS=(
    out/target/product/tb371fc/vendor/bin/hw/android.hardware.composer.hwc3-service.drm
    out/target/product/tb371fc/vendor/lib64/libv4l2_codec2_common.so
    out/target/product/tb371fc/vendor/lib64/libv4l2_codec2_components.so
    out/target/product/tb371fc/vendor/lib64/libv4l2_codec2_v4l2.so
    out/target/product/tb371fc/vendor/bin/hw/android.hardware.graphics.allocator-service.minigbm
    out/target/product/tb371fc/vendor/lib64/hw/mapper.minigbm.so
    out/target/product/tb371fc/vendor/lib64/hw/gralloc.minigbm.so
    out/target/product/tb371fc/vendor/lib64/libminigbm_gralloc.so
)
"$AOSP/prebuilts/build-tools/linux-x86/bin/ninja" -j4 -f out/combined-tb371fc.ninja "${TARGETS[@]}"
for t in "${TARGETS[@]}"; do
    rel=${t#out/target/product/tb371fc/vendor/}
    mkdir -p "$WORK/bins/$(dirname "$rel")"
    cp -f "$t" "$WORK/bins/$rel"
done
NINJA_BUILD

# 5. Verify 64-bit AArch64 + 16 KiB alignment on ALL 8 rebuilt ELFs
for f in $(find "$WORK/bins" -type f); do
    readelf -h "$f" | grep -q "AArch64"
    BAD=$(readelf -l "$f" | grep -A1 'LOAD ' | awk '/0x/ && $NF ~ /^0x/ {print $NF}' | grep -vE '^0x(4000|8000|10000)$' || true)
    test -z "$BAD"
done
echo "GATE all_8_elf_16k: PASS"

# 6. Pack vendor-venus10-01.raw based on vendor-smooth05.raw
mount -t erofs -o loop,ro "$BASE" "$WORK/orig"
cleanup() {
    mountpoint -q "$WORK/check" && umount "$WORK/check"
    mountpoint -q "$WORK/orig" && umount "$WORK/orig"
}
trap cleanup EXIT

cp -a "$WORK/orig/." "$WORK/stage/vendor/"
for f in $(cd "$WORK/bins" && find . -type f); do
    cp -f "$WORK/bins/$f" "$WORK/stage/vendor/$f"
    case "$f" in
        ./bin/*) chmod 0755 "$WORK/stage/vendor/$f" ;;
        *) chmod 0644 "$WORK/stage/vendor/$f" ;;
    esac
done

"$BIN/mkfs.erofs" -zlz4hc -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -T 1230768000 --mount-point=/vendor --file-contexts="$FC" "$WORK/vendor-venus10-01.raw" "$WORK/stage/vendor" > "$WORK/mkfs.log" 2>&1
SZ=$(stat -c %s "$WORK/vendor-venus10-01.raw")
test "$SZ" -le 580661248
"$BIN/fsck.erofs" "$WORK/vendor-venus10-01.raw"
echo "GATE fsck.erofs: PASS ($SZ bytes)"

mount -t erofs -o loop,ro "$WORK/vendor-venus10-01.raw" "$WORK/check"
UNLAB=$(python3 - "$WORK/check" <<'PY'
import os, sys
root = sys.argv[1]
bad = 0
for dp, dns, fns in os.walk(root):
    for p in [dp] + [os.path.join(dp, f) for f in fns]:
        ctx = os.getxattr(p, "security.selinux", follow_symlinks=False).decode("utf-8", "replace").rstrip("\x00")
        if "unlabeled" in ctx or not ctx:
            bad += 1
print(bad)
PY
)
echo "GATE unlabeled_count: $UNLAB"
test "$UNLAB" -eq 0

cp -f "$WORK/vendor-venus10-01.raw" "$OUT"
sha256sum "$OUT"
