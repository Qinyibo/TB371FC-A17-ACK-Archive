#!/usr/bin/env bash
set -euo pipefail

AOSP=/mnt/aosp17/aosp17-qpr2-work
CB=/var/tmp/tb371fc-power-1212a/unified-1213/board-1213
OUTVARS=$CB/out-vars
BIN=$OUTVARS/host/linux-x86/bin
N09=$CB/boot-source/native09
V4L2_ORIG=$N09/v4l2_codec2
REPO=/mnt/c/Users/<HOSTUSER>/.codex/worktrees/tb371fc-a17-batch3/TB371FC-Kernel-Evolution/aosp17
BASE=/mnt/d/capture/TB371FC-20261215-VENUS10/vendor-venus10-01.raw
FC=/mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/m5-enforcing86/fc86.txt
WORK=/mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/venus10_01
OUT=/mnt/d/capture/TB371FC-20261215-VENUS10/vendor-venus10-02.raw

# 1. Patch V4L2Device.cpp:1719 in existing WORK/v4l2_patch to expose PROFILE_HEVC_MAIN_10
python3 - "$WORK/v4l2_patch/v4l2/V4L2Device.cpp" <<'PY'
import sys
p = sys.argv[1]
txt = open(p, "r", encoding="utf-8").read()
old = '''            profiles = {
                    C2Config::PROFILE_HEVC_MAIN,
            };'''
new = '''            profiles = {
                    C2Config::PROFILE_HEVC_MAIN,
                    C2Config::PROFILE_HEVC_MAIN_10,
            };'''
if new not in txt:
    assert old in txt, "Target block not found in V4L2Device.cpp"
    open(p, "w", encoding="utf-8", newline="\n").write(txt.replace(old, new, 1))
PY

# Update unified patch in repo
{
    for rel in \
        common/include/v4l2_codec2/common/VideoTypes.h \
        common/VideoTypes.cpp \
        common/include/v4l2_codec2/common/Fourcc.h \
        common/Fourcc.cpp \
        components/DecodeInterface.cpp \
        v4l2/include/v4l2_codec2/v4l2/V4L2Decoder.h \
        v4l2/V4L2Decoder.cpp \
        v4l2/V4L2Device.cpp; do
        diff -u --label "a/$rel" --label "b/$rel" "$V4L2_ORIG/$rel" "$WORK/v4l2_patch/$rel" || true
    done
} > "$REPO/patches/v4l2_codec2-0001-p010-and-hevc-main10.patch"

# 2. Incremental ninja -j4 rebuild of libv4l2_codec2_v4l2.so ONLY (reuses ovl_upper!)
export AOSP CB OUTVARS WORK
unshare --mount --propagation private bash -se <<'NINJA_BUILD'
set -euo pipefail
cd "$CB/native"
for dir in .repo */; do
    case "$dir" in out/|vendor/) continue;; esac
    mount --bind "$AOSP/$dir" "$dir"
    mount -o remount,bind,ro "$dir"
done
mount --bind "$WORK/v4l2_patch" external/v4l2_codec2
mount -t overlay overlay -o "lowerdir=$OUTVARS,upperdir=$WORK/ovl_upper,workdir=$WORK/ovl_work" out

"$AOSP/prebuilts/build-tools/linux-x86/bin/ninja" -j4 -f out/combined-tb371fc.ninja \
    out/target/product/tb371fc/vendor/lib64/libv4l2_codec2_v4l2.so
cp -f out/target/product/tb371fc/vendor/lib64/libv4l2_codec2_v4l2.so "$WORK/bins/lib64/libv4l2_codec2_v4l2.so"
NINJA_BUILD

# 3. Verify 16 KiB AArch64 ELF
python3 - "$WORK/bins/lib64/libv4l2_codec2_v4l2.so" <<'PY'
import subprocess, sys
p = sys.argv[1]
assert "AArch64" in subprocess.check_output(["readelf", "-h", p], text=True)
for line in subprocess.check_output(["readelf", "-lW", p], text=True).splitlines():
    parts = line.split()
    if parts and parts[0] == "LOAD":
        assert int(parts[-1], 16) >= 0x4000
print("GATE libv4l2_codec2_v4l2_16k: PASS")
PY

# 4. Pack vendor-venus10-02.raw based on vendor-venus10-01.raw
rm -rf "$WORK/orig2" "$WORK/stage2" "$WORK/check2"
mkdir -p "$WORK/orig2" "$WORK/stage2/vendor" "$WORK/check2"
mount -t erofs -o loop,ro "$BASE" "$WORK/orig2"
cleanup() {
    mountpoint -q "$WORK/check2" && umount "$WORK/check2"
    mountpoint -q "$WORK/orig2" && umount "$WORK/orig2"
}
trap cleanup EXIT

cp -a "$WORK/orig2/." "$WORK/stage2/vendor/"
cp -f "$WORK/bins/lib64/libv4l2_codec2_v4l2.so" "$WORK/stage2/vendor/lib64/libv4l2_codec2_v4l2.so"
chmod 0644 "$WORK/stage2/vendor/lib64/libv4l2_codec2_v4l2.so"

"$BIN/mkfs.erofs" -zlz4hc -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -T 1230768000 --mount-point=/vendor --file-contexts="$FC" "$WORK/vendor-venus10-02.raw" "$WORK/stage2/vendor" > "$WORK/mkfs2.log" 2>&1
SZ=$(stat -c %s "$WORK/vendor-venus10-02.raw")
test "$SZ" -le 580661248
"$BIN/fsck.erofs" "$WORK/vendor-venus10-02.raw"
echo "GATE fsck.erofs: PASS ($SZ bytes)"

mount -t erofs -o loop,ro "$WORK/vendor-venus10-02.raw" "$WORK/check2"
UNLAB=$(python3 - "$WORK/check2" <<'PY'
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

cp -f "$WORK/vendor-venus10-02.raw" "$OUT"
sha256sum "$OUT"
