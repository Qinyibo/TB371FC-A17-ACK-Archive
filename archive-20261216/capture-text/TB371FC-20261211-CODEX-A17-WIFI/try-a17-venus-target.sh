#!/usr/bin/env bash
set -euo pipefail
p=/mnt/aosp17/aosp17-qpr2-work
cd "$p"
target=external.v4l2_codec2-libv4l2_codec2_v4l2-android_vendor_arm64_armv8-a_shared-checkbuild-soong
log=/mnt/d/capture/TB371FC-20261211-CODEX-A17-WIFI/venus-ninja-combined-dry-run.txt
prebuilts/build-tools/linux-x86/bin/ninja -n -f out/combined-tb371fc.ninja "$target" > "$log" 2>&1
tail -n 12 "$log"