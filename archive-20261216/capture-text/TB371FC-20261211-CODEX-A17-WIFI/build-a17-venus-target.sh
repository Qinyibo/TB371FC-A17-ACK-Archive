#!/usr/bin/env bash
set -euo pipefail
cd /mnt/aosp17/aosp17-qpr2-work
if pgrep -x ninja; then
    printf 'Another Ninja is active\n' >&2
    exit 3
fi
venv=$(mktemp -d /var/tmp/tb371fc-venus-python.XXXXXX)
python3 -m venv --without-pip "$venv"
export PATH="$venv/bin:$PATH"
log=/mnt/d/capture/TB371FC-20261211-CODEX-A17-WIFI/venus-ninja-build-python.txt
target=external.v4l2_codec2-libv4l2_codec2_v4l2-android_vendor_arm64_armv8-a_shared-checkbuild-soong
prebuilts/build-tools/linux-x86/bin/ninja -j4 -f out/combined-tb371fc.ninja "$target" > "$log" 2>&1
tail -n 12 "$log"