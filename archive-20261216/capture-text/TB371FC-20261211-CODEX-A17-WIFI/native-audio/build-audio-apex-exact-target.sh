#!/usr/bin/env bash
set -euo pipefail

cd /mnt/aosp17/aosp17-qpr2-work
target=out/soong/.intermediates/hardware/interfaces/audio/aidl/default/apex/com.android.hardware.audio/com.android.hardware.audio/android_common_com.android.hardware.audio/com.android.hardware.audio.apex
test -s out/combined-tb371fc.ninja
tools_env=$(mktemp -d /var/tmp/tb371fc-native-audio-ninja.XXXXXX)
python3 -m venv --without-pip "$tools_env"
export PATH="$tools_env/bin:$PATH"
ninja=prebuilts/build-tools/linux-x86/bin/ninja
"$ninja" -f out/combined-tb371fc.ninja -j4 -n "$target" | tail -n 3
"$ninja" -f out/combined-tb371fc.ninja -j4 "$target"
sha256sum "$target"
