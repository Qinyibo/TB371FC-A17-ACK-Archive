#!/usr/bin/env bash
set -euo pipefail
p=/mnt/aosp17/aosp17-qpr2-work
find "$p/out/target/product/tb371fc" -maxdepth 6 \( -iname '*v4l2*.apex' -o -iname '*c2-service*v4l2*' -o -iname 'audio_policy_configuration.xml' \) -print
grep -n -m 8 -F 'android.hardware.media.c2-service-v4l2' "$p/out/build-tb371fc.ninja"