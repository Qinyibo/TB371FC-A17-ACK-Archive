#!/usr/bin/env bash
set -euo pipefail

AOSP=/mnt/aosp17/aosp17-qpr2-work
CB=/var/tmp/tb371fc-power-1212a/unified-1213/board-1213
OUTVARS=$CB/out-vars
BIN=$OUTVARS/host/linux-x86/bin
REPO=/mnt/c/Users/<HOSTUSER>/.codex/worktrees/tb371fc-a17-batch3/TB371FC-Kernel-Evolution/aosp17
DEV=$REPO/device/lenovo/tb371fc
BASE=/mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/m5-enforcing86/pack86.XXdTRYjB/vendor.raw
FC=/mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/m5-enforcing86/fc86.txt
WORK=/mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/smooth04
OUT=/mnt/d/capture/TB371FC-20261214-SMOOTH/vendor-smooth04.raw
PATCH_OUT=$REPO/patches/drm_hwcomposer-0001-dedup-cursor-and-ignore-default-colorspace.patch

rm -rf "$WORK"
mkdir -p "$WORK"/{src_patch,ovl_upper,ovl_work,ovl_merged,orig,stage/vendor,check}

# 1. Prepare patched copies of the 2 drm_hwcomposer files (do NOT dirty clean AOSP tree)
cp "$AOSP/external/drm_hwcomposer/drm/DrmDisplayPipeline.cpp" "$WORK/src_patch/DrmDisplayPipeline.cpp"
cp "$AOSP/external/drm_hwcomposer/compositor/CompositionPlanner.h" "$WORK/src_patch/CompositionPlanner.h"

python3 - "$WORK/src_patch/DrmDisplayPipeline.cpp" "$WORK/src_patch/CompositionPlanner.h" <<'PY'
import sys

p_cpp, p_h = sys.argv[1], sys.argv[2]

# Patch 1: Deduplicate per-frame multiple cursor plane warning
cpp = open(p_cpp, "r", encoding="utf-8").read()
old_cpp = '''        if (cursor) {
          ALOGW(
              "Encountered multiple cursor planes for CRTC %d. Ignoring "
              "plane %d",
              crtc->Get()->GetId(), plane->GetId());
        } else {'''
new_cpp = '''        if (cursor) {
          static bool warned_multi_cursor = false;
          if (!warned_multi_cursor) {
            warned_multi_cursor = true;
            ALOGW(
                "Encountered multiple cursor planes for CRTC %d. Ignoring "
                "plane %d",
                crtc->Get()->GetId(), plane->GetId());
          }
        } else {'''
assert old_cpp in cpp, "Target block not found in DrmDisplayPipeline.cpp"
open(p_cpp, "w", encoding="utf-8", newline="\n").write(cpp.replace(old_cpp, new_cpp, 1))

# Patch 2: Ignore HwcColorspace::kDefault (UNKNOWN) when checking mixed colorspaces
hdr = open(p_h, "r", encoding="utf-8").read()
old_h = '''    const auto colorspace = get_colorspace(layers.front());
    return std::any_of(layers.begin() + 1, layers.end(),
                       [&](const auto& item) {
                         return get_colorspace(item) != colorspace;
                       });'''
new_h = '''    using Cs = std::decay_t<decltype(get_colorspace(layers.front()))>;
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
assert old_h in hdr, "Target block not found in CompositionPlanner.h"
open(p_h, "w", encoding="utf-8", newline="\n").write(hdr.replace(old_h, new_h, 1))
PY

# Export clean unified patch for reproducibility
{
    diff -u --label a/drm/DrmDisplayPipeline.cpp --label b/drm/DrmDisplayPipeline.cpp \
        "$AOSP/external/drm_hwcomposer/drm/DrmDisplayPipeline.cpp" "$WORK/src_patch/DrmDisplayPipeline.cpp" || true
    diff -u --label a/compositor/CompositionPlanner.h --label b/compositor/CompositionPlanner.h \
        "$AOSP/external/drm_hwcomposer/compositor/CompositionPlanner.h" "$WORK/src_patch/CompositionPlanner.h" || true
} > "$PATCH_OUT"
echo "PATCH_SAVED: $(wc -l < "$PATCH_OUT") lines"

# 2. Incremental ninja -j4 build of android.hardware.composer.hwc3-service.drm inside private mount namespace
export AOSP CB OUTVARS WORK
unshare --mount --propagation private bash -se <<'NINJA_BUILD'
set -euo pipefail
cd "$CB/native"
for dir in .repo */; do
    case "$dir" in out/|vendor/) continue;; esac
    mount --bind "$AOSP/$dir" "$dir"
    mount -o remount,bind,ro "$dir"
done
mount --bind "$WORK/src_patch/DrmDisplayPipeline.cpp" external/drm_hwcomposer/drm/DrmDisplayPipeline.cpp
mount --bind "$WORK/src_patch/CompositionPlanner.h" external/drm_hwcomposer/compositor/CompositionPlanner.h
mount -t overlay overlay -o "lowerdir=$OUTVARS,upperdir=$WORK/ovl_upper,workdir=$WORK/ovl_work" out

"$AOSP/prebuilts/build-tools/linux-x86/bin/ninja" -j4 -f out/combined-tb371fc.ninja \
    out/target/product/tb371fc/vendor/bin/hw/android.hardware.composer.hwc3-service.drm
cp -f out/target/product/tb371fc/vendor/bin/hw/android.hardware.composer.hwc3-service.drm "$WORK/hwc3-service.drm"
NINJA_BUILD

# 3. Verify 64-bit AARCH64 + 16 KiB alignment of new hwc3 binary
readelf -h "$WORK/hwc3-service.drm" | grep -q "AArch64"
ALIGN_CHECK=$(readelf -l "$WORK/hwc3-service.drm" | awk '$1=="LOAD" {print $NF}' | grep -vE '^0x(4000|8000|10000)$' || true)
test -z "$ALIGN_CHECK"
echo "GATE hwc3_16k_elf: PASS ($(stat -c %s "$WORK/hwc3-service.drm") bytes, sha256=$(sha256sum "$WORK/hwc3-service.drm" | awk '{print $1}'))"

# 4. Pack vendor-smooth04.raw based on m5-enforcing86 + new hwc3 + smooth03 configs
mount -t erofs -o loop,ro "$BASE" "$WORK/orig"
cleanup() {
    mountpoint -q "$WORK/check" && umount "$WORK/check"
    mountpoint -q "$WORK/orig" && umount "$WORK/orig"
}
trap cleanup EXIT

cp -a "$WORK/orig/." "$WORK/stage/vendor/"
cp -f "$WORK/hwc3-service.drm" "$WORK/stage/vendor/bin/hw/android.hardware.composer.hwc3-service.drm"
chmod 0755 "$WORK/stage/vendor/bin/hw/android.hardware.composer.hwc3-service.drm"

tr -d '\r' < "$DEV/rootdir/init.tb371fc.rc" > "$WORK/stage/vendor/etc/init/init.tb371fc.rc"
chmod 0644 "$WORK/stage/vendor/etc/init/init.tb371fc.rc"
tr -d '\r' < "$DEV/power/powerhint.json" > "$WORK/stage/vendor/etc/powerhint.json"
chmod 0644 "$WORK/stage/vendor/etc/powerhint.json"
python3 -m json.tool "$WORK/stage/vendor/etc/powerhint.json" > /dev/null

python3 - "$WORK/stage/vendor/build.prop" <<'PY'
import sys
p = sys.argv[1]
txt = open(p, "r", encoding="utf-8").read()
props = [
    "ro.surface_flinger.use_content_detection_for_refresh_rate=true",
    "ro.surface_flinger.set_idle_timer_ms=1500",
    "ro.surface_flinger.set_touch_timer_ms=1500",
    "ro.surface_flinger.set_display_power_timer_ms=1000",
]
for line in props:
    k = line.split("=")[0] + "="
    assert k not in txt, f"duplicate prop {k}"
if not txt.endswith("\n"):
    txt += "\n"
txt += "\n".join(props) + "\n"
open(p, "w", encoding="utf-8", newline="\n").write(txt)
PY

python3 - "$WORK/stage/vendor/etc/selinux/vendor_sepolicy.cil" <<'PY'
import sys
p = sys.argv[1]
txt = open(p, "r", encoding="utf-8").read()
gline = '(genfscon sysfs "/devices/platform/soc@0/9c0000.geniqup/994000.i2c/i2c-5/5-0011/backlight/panel0-backlight/bl_power" (u object_r vendor_tb_brightness ((s0) (s0))))'
aline = '(allow hal_graphics_composer_default vendor_tb_brightness (file (ioctl read write getattr lock append map open watch watch_reads)))'
if gline not in txt:
    txt = txt + ("\n" if not txt.endswith("\n") else "") + gline + "\n"
if aline not in txt:
    txt = txt + aline + "\n"
open(p, "w", encoding="utf-8", newline="\n").write(txt)
PY

# 5. Full gates
"$BIN/host_init_verifier" "$WORK/stage/vendor/etc/init/init.tb371fc.rc"
echo "GATE host_init_verifier: PASS"

"$BIN/secilc" -m -M true -G -N -c 30 \
    /mnt/d/capture/TB371FC-20261214-SMOOTH/plat_sepolicy.cil \
    /mnt/d/capture/TB371FC-20261214-SMOOTH/202704.cil \
    "$WORK/stage/vendor/etc/selinux/plat_pub_versioned.cil" \
    "$WORK/stage/vendor/etc/selinux/vendor_sepolicy.cil" \
    -o "$WORK/test_policy" -f /dev/null
rm -f "$WORK/test_policy"
echo "GATE secilc REAL: PASS"

"$BIN/mkfs.erofs" -zlz4hc -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -T 1230768000 --mount-point=/vendor --file-contexts="$FC" "$WORK/vendor-smooth04.raw" "$WORK/stage/vendor" > "$WORK/mkfs.log" 2>&1
SZ=$(stat -c %s "$WORK/vendor-smooth04.raw")
test "$SZ" -le 580661248
"$BIN/fsck.erofs" "$WORK/vendor-smooth04.raw"
echo "GATE fsck.erofs: PASS ($SZ bytes)"

mount -t erofs -o loop,ro "$WORK/vendor-smooth04.raw" "$WORK/check"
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
cmp -s "$WORK/hwc3-service.drm" "$WORK/check/bin/hw/android.hardware.composer.hwc3-service.drm"
echo "GATE hwc3_packed_exact: PASS"

cp -f "$WORK/vendor-smooth04.raw" "$OUT"
sha256sum "$OUT"
