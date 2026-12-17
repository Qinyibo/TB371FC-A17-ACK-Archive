#!/usr/bin/env bash
set -euo pipefail

DIR=/mnt/d/capture/TB371FC-20261215-VENUS10
AOSP=/mnt/aosp17/aosp17-qpr2-work
OUTVARS=/var/tmp/tb371fc-power-1212a/unified-1213/board-1213/out-vars
CLANG=$AOSP/prebuilts/clang/host/linux-x86/clang-r596125/bin/clang
CRT_DIR=$OUTVARS/soong/.intermediates/bionic/libc

ffmpeg -y -hide_banner -loglevel error \
    -f lavfi -i "testsrc2=size=1920x1080:rate=30:duration=0.4" \
    -an -vf "format=yuv420p" -c:v libx265 -preset ultrafast -profile:v main \
    -x265-params "keyint=12:bframes=2:log-level=error" \
    -f hevc "$DIR/hevc_1080p_8bit.h265"

CRTBEGIN=$(ls "$CRT_DIR"/crtbegin_dynamic/*arm64*/crtbegin_dynamic.o | head -n 1)
CRTEND=$(ls "$CRT_DIR"/crtend_android/*arm64*/crtend_android.o | head -n 1)
LIBC_SO=$(ls "$CRT_DIR"/libc/*arm64*shared*/libc.so | grep -v hwasan | head -n 1)
LIBDL_SO=$(ls "$OUTVARS"/soong/.intermediates/bionic/libdl/libdl/*arm64*shared*/libdl.so | grep -v hwasan | head -n 1)

"$CLANG" --target=aarch64-linux-android35 -O2 -Wall -fPIE -pie \
    -nostdlib -nostdlibinc \
    -isystem "$AOSP/bionic/libc/include" \
    -isystem "$AOSP/bionic/libc/kernel/uapi" \
    -isystem "$AOSP/bionic/libc/kernel/uapi/asm-arm64" \
    -isystem "$AOSP/bionic/libc/kernel/android/uapi" \
    -Wl,--dynamic-linker=/system/bin/linker64 \
    "$CRTBEGIN" "$DIR/c2_hevc_e2e_probe.c" "$LIBC_SO" "$LIBDL_SO" "$CRTEND" \
    -o "$DIR/c2_hevc_e2e_probe"
ls -lh "$DIR/c2_hevc_e2e_probe" "$DIR/hevc_1080p_8bit.h265"
