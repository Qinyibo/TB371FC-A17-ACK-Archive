#!/bin/bash
set -euo pipefail
dst=/mnt/d/capture/test-184-ack-ufs-fbe
ramdisk="$dst/android16-sdk-arm64-ramdisk.img"
test "$(sha256sum "$ramdisk" | cut -d ' ' -f1)" = 216cc9bc4f4ade4a1b300b6d79e6907f07517d61d131b91dac2bad70854f901c
unpacked=$(mktemp -d /var/tmp/tb371fc-a16-sdk-init.XXXXXX)
mkdir "$unpacked/files"
codec=$(file -b "$ramdisk")
printf 'ramdisk %s\n' "$codec"
case "$codec" in
    *gzip*) gzip -dc "$ramdisk" > "$unpacked/sdk.cpio";;
    *LZ4*) python3 -B "$dst/decode-lz4-legacy.py" "$ramdisk" > "$unpacked/sdk.cpio";;
    *) exit 2;;
esac
cpio --quiet -it < "$unpacked/sdk.cpio" > "$unpacked/sdk.list"
grep -E '(^|/)(init|snapuserd|fstab[^/]*|ramdisk\.prop)$' "$unpacked/sdk.list" | head -35
(cd "$unpacked/files"; cpio --quiet --no-absolute-filenames -idm init snapuserd system/bin/snapuserd < "$unpacked/sdk.cpio")
init="$unpacked/files/init"
test -f "$init"
test ! -L "$init"
file "$init"
readelf -h "$init" | grep AArch64
if readelf -l "$init" | grep INTERP; then exit 2; fi
strings "$init" > "$unpacked/init.strings"
grep -m 1 'Failed to mount required partitions early' "$unpacked/init.strings"
grep -m 1 selinux_setup "$unpacked/init.strings"
sha256sum "$init"
install -m 0755 "$init" "$dst/aosp-android16-init-first-stage"
if [ -f "$unpacked/files/snapuserd" ] && [ ! -L "$unpacked/files/snapuserd" ]; then
    file "$unpacked/files/snapuserd"
    sha256sum "$unpacked/files/snapuserd"
fi
