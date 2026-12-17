#!/usr/bin/env bash
set -euo pipefail

DIR=/mnt/d/capture/TB371FC-20261215-VENUS10
AOSP=/mnt/aosp17/aosp17-qpr2-work
OUTVARS=/var/tmp/tb371fc-power-1212a/unified-1213/board-1213/out-vars
CLANG=$AOSP/prebuilts/clang/host/linux-x86/clang-r596125/bin/clang

# 1. Generate silent 4K 10-bit HEVC (Main 10, BT.2020 PQ) and 4K 8-bit HEVC Annex-B bitstreams
ffmpeg -y -hide_banner -loglevel error \
    -f lavfi -i "testsrc2=size=3840x2160:rate=30:duration=0.4" \
    -an -vf "format=yuv420p10le" -c:v libx265 -preset ultrafast -profile:v main10 \
    -x265-params "keyint=12:bframes=2:colorprim=bt2020:transfer=smpte2084:colormatrix=bt2020nc:log-level=error" \
    -f hevc "$DIR/hevc_4k_10bit.h265"

ffmpeg -y -hide_banner -loglevel error \
    -f lavfi -i "testsrc2=size=3840x2160:rate=30:duration=0.4" \
    -an -vf "format=yuv420p" -c:v libx265 -preset ultrafast -profile:v main \
    -x265-params "keyint=12:bframes=2:log-level=error" \
    -f hevc "$DIR/hevc_4k_8bit.h265"

ls -lh "$DIR/hevc_4k_10bit.h265" "$DIR/hevc_4k_8bit.h265"

# 2. Compile AArch64 probe using AOSP 17 clang + bionic sysroot
BIONIC_LIB=$OUTVARS/target/product/tb371fc/obj/SHARED_LIBRARIES/libc_intermediates
CRT_DIR=$OUTVARS/soong/.intermediates/bionic/libc
CRTBEGIN=$(find "$CRT_DIR/crtbegin_dynamic" -name "crtbegin_dynamic.o" | grep android_arm64 | head -n 1)
CRTEND=$(find "$CRT_DIR/crtend_android" -name "crtend_android.o" | grep android_arm64 | head -n 1)
LIBC_SO=$(find "$CRT_DIR/libc" -name "libc.so" | grep android_arm64 | grep -v hwasan | head -n 1)

"$CLANG" --target=aarch64-linux-android35 -O2 -Wall -fPIE -pie \
    -nostdlib -nostdlibinc \
    -isystem "$AOSP/bionic/libc/include" \
    -isystem "$AOSP/bionic/libc/kernel/uapi" \
    -isystem "$AOSP/bionic/libc/kernel/uapi/asm-arm64" \
    -isystem "$AOSP/bionic/libc/kernel/android/uapi" \
    -Wl,--dynamic-linker=/system/bin/linker64 \
    "$CRTBEGIN" "$DIR/venus_10bit_probe.c" "$LIBC_SO" "$CRTEND" \
    -o "$DIR/venus_10bit_probe"

file "$DIR/venus_10bit_probe"
