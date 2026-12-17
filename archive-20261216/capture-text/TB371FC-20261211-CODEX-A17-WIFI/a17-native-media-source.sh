#!/usr/bin/env bash
set -euo pipefail
p=/mnt/aosp17/aosp17-qpr2-work
for n in hardware/interfaces/audio/aidl/default external/v4l2_codec2 frameworks/av/media/codec2; do
    if [[ -d "$p/$n" ]]; then
        find "$p/$n" -maxdepth 2 -type f \( -name Android.bp -o -name 'Module*.cpp' -o -iname '*alsa*' \) | head -n 30
    fi
done
grep -nE 'PRODUCT_CHARACTERISTICS|window_extensions|Audio|audio|wpa_supplicant' "$p/device/lenovo/tb371fc/tb371fc.mk"
grep -nE 'name:.*(audio.service-aidl|module)' "$p/hardware/interfaces/audio/aidl/default/Android.bp" | head -n 22