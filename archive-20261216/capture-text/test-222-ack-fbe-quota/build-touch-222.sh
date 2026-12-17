#!/bin/bash
set -euo pipefail
build=/mnt/d/capture/test-222-ack-fbe-quota
original=/var/tmp/tb371fc-ack-touch.bgjJaq
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
out=$(cat "$build/kernel-out.txt")
case "$out" in /var/tmp/tb371fc-222-fbe-quota.*) ;; *) exit 2 ;; esac
(cd "$build"; sha256sum -c SHA256SUMS)
cmp "$out/Module.symvers" "$build/Module.symvers"
printf '%s  %s\n' f7e3e49e5a33bf09ed9e2bfac04a4c78d604af6ca54cbb62bc61d6d3981cc4fa \
    "$original/candidate/modules/nt36523_ts.ko" | sha256sum -c
ext=$(mktemp -d /var/tmp/tb371fc-touch-222.XXXXXX)
for source in Makefile nt36xxx.c nt36xxx.h nt36xxx_fw_update.c nt36xxx_mem_map.h; do
    install -m0644 "$original/src/$source" "$ext/$source"
done
(cd "$ext"; sha256sum Makefile nt36xxx.c nt36xxx.h nt36xxx_fw_update.c nt36xxx_mem_map.h) \
    > "$build/touch-source.sha256"
make -C "$out" M="$ext" ARCH=arm64 LLVM=1 LLVM_IAS=1 CONFIG_TOUCHSCREEN_NT36523_SPI=m modules
llvm-strip --strip-debug "$ext/nt36523_ts.ko"
install -m0644 "$ext/nt36523_ts.ko" "$build/nt36523_ts.ko"
(cd "$build"; sha256sum nt36523_ts.ko > touch.sha256; sha256sum -c touch.sha256)
