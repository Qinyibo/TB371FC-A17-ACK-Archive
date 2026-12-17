#!/usr/bin/env bash
set -euo pipefail

AOSP=/mnt/aosp17/aosp17-qpr2-work
CB=/var/tmp/tb371fc-power-1212a/unified-1213/board-1213
OUTVARS=$CB/out-vars
BIN=$OUTVARS/host/linux-x86/bin
BASE=/mnt/d/capture/TB371FC-20261215-VENUS10/vendor-venus10-03.raw
FC=/mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/m5-enforcing86/fc86.txt
WORK=/mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/venus10_01
OUT=/mnt/d/capture/TB371FC-20261215-VENUS10/vendor-venus10-04.raw

# 1. Rebuild libv4l2_codec2_v4l2.so (and components) against updated DecodeComponent.h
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
    out/target/product/tb371fc/vendor/lib64/libv4l2_codec2_components.so \
    out/target/product/tb371fc/vendor/lib64/libv4l2_codec2_v4l2.so
cp -f out/target/product/tb371fc/vendor/lib64/libv4l2_codec2_components.so "$WORK/bins/lib64/libv4l2_codec2_components.so"
cp -f out/target/product/tb371fc/vendor/lib64/libv4l2_codec2_v4l2.so "$WORK/bins/lib64/libv4l2_codec2_v4l2.so"
NINJA_BUILD

# 2. Verify 16 KiB AArch64 ELF on both
python3 - "$WORK/bins/lib64/libv4l2_codec2_components.so" "$WORK/bins/lib64/libv4l2_codec2_v4l2.so" <<'PY'
import subprocess, sys
for p in sys.argv[1:]:
    assert "AArch64" in subprocess.check_output(["readelf", "-h", p], text=True)
    for line in subprocess.check_output(["readelf", "-lW", p], text=True).splitlines():
        parts = line.split()
        if parts and parts[0] == "LOAD":
            assert int(parts[-1], 16) >= 0x4000
print("GATE both_v4l2_libs_16k: PASS")
PY

# 3. Pack vendor-venus10-04.raw
rm -rf "$WORK/orig4" "$WORK/stage4" "$WORK/check4"
mkdir -p "$WORK/orig4" "$WORK/stage4/vendor" "$WORK/check4"
mount -t erofs -o loop,ro "$BASE" "$WORK/orig4"
cleanup() {
    mountpoint -q "$WORK/check4" && umount "$WORK/check4"
    mountpoint -q "$WORK/orig4" && umount "$WORK/orig4"
}
trap cleanup EXIT

cp -a "$WORK/orig4/." "$WORK/stage4/vendor/"
cp -f "$WORK/bins/lib64/libv4l2_codec2_components.so" "$WORK/stage4/vendor/lib64/libv4l2_codec2_components.so"
cp -f "$WORK/bins/lib64/libv4l2_codec2_v4l2.so" "$WORK/stage4/vendor/lib64/libv4l2_codec2_v4l2.so"
chmod 0644 "$WORK/stage4/vendor/lib64/libv4l2_codec2_components.so" "$WORK/stage4/vendor/lib64/libv4l2_codec2_v4l2.so"

"$BIN/mkfs.erofs" -zlz4hc -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -T 1230768000 --mount-point=/vendor --file-contexts="$FC" "$WORK/vendor-venus10-04.raw" "$WORK/stage4/vendor" > "$WORK/mkfs4.log" 2>&1
SZ=$(stat -c %s "$WORK/vendor-venus10-04.raw")
test "$SZ" -le 580661248
"$BIN/fsck.erofs" "$WORK/vendor-venus10-04.raw"
echo "GATE fsck.erofs: PASS ($SZ bytes)"

mount -t erofs -o loop,ro "$WORK/vendor-venus10-04.raw" "$WORK/check4"
UNLAB=$(python3 - "$WORK/check4" <<'PY'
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

cp -f "$WORK/vendor-venus10-04.raw" "$OUT"
sha256sum "$OUT"
