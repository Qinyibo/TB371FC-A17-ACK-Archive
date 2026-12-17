#!/usr/bin/env bash
set -euo pipefail
p=/mnt/aosp17/aosp17-qpr2-work
b="$p/out/target/product/tb371fc"
grep -nE 'keystore|ANDROID_WPA|MAINLINE|mainline_supplicant|cflags' "$p/external/wpa_supplicant_8/wpa_supplicant/Android.bp" | head -n 110
find "$b"/vendor "$b"/system "$b"/apex -name '*keystore*wifi*' -o -name 'android.system.wifi.keystore*'
for f in "$b"/vendor/lib64/*keystore*wifi* "$b"/vendor/lib64/android.system.wifi.keystore*; do
  if [[ -f "$f" ]]; then
    sha256sum "$f"
    readelf -d "$f" | grep NEEDED
  fi
done
cat "$b"/vendor/etc/init/android.hardware.wifi.supplicant-service.rc