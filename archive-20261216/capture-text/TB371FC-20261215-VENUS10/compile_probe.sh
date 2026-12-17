#!/usr/bin/env bash
set -euo pipefail

DIR=/mnt/d/capture/TB371FC-20261215-VENUS10
AOSP=/mnt/aosp17/aosp17-qpr2-work
OUTVARS=/var/tmp/tb371fc-power-1212a/unified-1213/board-1213/out-vars
CLANG=$AOSP/prebuilts/clang/host/linux-x86/clang-r596125/bin/clang
CRT_DIR=$OUTVARS/soong/.intermediates/bionic/libc

CRTBEGIN=$(ls "$CRT_DIR"/crtbegin_dynamic/*arm64*/crtbegin_dynamic.o | head -n 1)
CRTEND=$(ls "$CRT_DIR"/crtend_android/*arm64*/crtend_android.o | head -n 1)
LIBC_SO=$(ls "$CRT_DIR"/libc/*arm64*shared*/libc.so | grep -v hwasan | head -n 1)

echo "CRTBEGIN=$CRTBEGIN"
echo "CRTEND=$CRTEND"
echo "LIBC_SO=$LIBC_SO"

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
