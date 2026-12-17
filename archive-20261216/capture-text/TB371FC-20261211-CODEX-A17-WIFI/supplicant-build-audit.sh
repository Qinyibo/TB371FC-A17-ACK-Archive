#!/usr/bin/env bash
set -euo pipefail
p=/mnt/aosp17/aosp17-qpr2-work
b="$p/out/target/product/tb371fc"
readelf -d "$b/vendor/bin/hw/wpa_supplicant"
find "$b" "$p/out/soong/.intermediates/hardware/interfaces/wifi" -name 'android.hardware.wifi.supplicant-V6-ndk.so' -print
grep -nE 'ParseInterface|NormalizeInterface|interface_names' "$p/system/core/init/service_parser.cpp" "$p/system/core/init/service_list.cpp"