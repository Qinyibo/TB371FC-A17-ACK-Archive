#!/usr/bin/env bash
set -euo pipefail
p=/mnt/aosp17/aosp17-qpr2-work
d=/mnt/d/capture/TB371FC-20261211-CODEX-A17-WIFI
cd "$p"
if pgrep -x ninja; then
    printf 'Another Ninja is active\n' >&2
    exit 3
fi
git -C external/v4l2_codec2 diff --quiet
git -C external/v4l2_codec2 apply --check "$d/native-venus/0001-v4l2-retain-queued-buffers.patch"
git -C external/v4l2_codec2 apply "$d/native-venus/0001-v4l2-retain-queued-buffers.patch"
venv=$(mktemp -d /var/tmp/tb371fc-venus-python.XXXXXX)
python3 -m venv --without-pip "$venv"
export PATH="$venv/bin:$PATH"
target=external.v4l2_codec2-libv4l2_codec2_v4l2-android_vendor_arm64_armv8-a_shared-checkbuild-soong
log="$d/native-venus/build-patched-venus.log"
prebuilts/build-tools/linux-x86/bin/ninja -j4 -f out/combined-tb371fc.ninja "$target" > "$log" 2>&1
lib=out/soong/.intermediates/external/v4l2_codec2/v4l2/libv4l2_codec2_v4l2/android_vendor_arm64_armv8-a_shared/libv4l2_codec2_v4l2.so
readelf -h "$lib" | grep -E 'Class|Machine'
cp "$lib" "$d/native-venus/libv4l2_codec2_v4l2.patched.so"
sha256sum "$d/native-venus/libv4l2_codec2_v4l2.patched.so"
tail -n 10 "$log"
