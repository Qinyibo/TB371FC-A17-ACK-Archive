#!/usr/bin/env bash
set -euo pipefail

root=${1:?Pass the verified native ramdisk tree}
out=${2:?Pass a new output image path}
test ! -e "$out"
capture=/mnt/d/capture/TB371FC-20261211-CODEX-A17-WIFI
base="$capture/native-audio/boot_a_RC12-native-qs-capture-v2.img"
host=/mnt/aosp17/aosp17-qpr2-work/out/host/linux-x86/bin
work=$(mktemp -d /var/tmp/tb371fc-native-boot-preflight.XXXXXX)

printf '%s  %s\n' 3518a784260fb3532c859fb7ca943e1001343971fb49906e822141ec368afb96 "$base" | sha256sum -c
printf '%s  %s\n' ddba36e4fc7840a71bbab7ff05f0564cee118e4ae15b9a2974c638b1f96acdb3 "$root/init" | sha256sum -c
if find "$root" \( -iname '*guard*' -o -iname '*postinstall*' -o -iname '*vendor-overlay*' \) \
    -print -quit | grep .; then
    echo 'Obsolete boot path remains in native ramdisk' >&2
    exit 1
fi
test "$(awk 'NF == 5 {print $2}' "$root/fstab.tb371fc" | paste -sd ' ' -)" = '/misc /metadata /vendor /system'
"$host/unpack_bootimg" --boot_img "$base" --out "$work/base" > "$work/header"
args=$(sed -n 's/^command line args: //p' "$work/header")
test -n "$args"
(cd "$root"; find . -print0 | LC_ALL=C sort -z | cpio --null --quiet -H newc -o | gzip -n -9) > "$work/ramdisk"
"$host/mkbootimg" --header_version 2 --kernel "$work/base/kernel" --ramdisk "$work/ramdisk" \
    --dtb "$work/base/dtb" --base 0 --kernel_offset 0x8000 --ramdisk_offset 0x1000000 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --pagesize 4096 --os_version 11.0.0 \
    --os_patch_level 2026-10 --cmdline "$args" -o "$work/native.img"
"$host/unpack_bootimg" --boot_img "$work/native.img" --out "$work/recheck"
cmp "$work/base/kernel" "$work/recheck/kernel"
cmp "$work/base/dtb" "$work/recheck/dtb"
cmp "$work/ramdisk" "$work/recheck/ramdisk"
test "$(stat -c %s "$work/native.img")" -le 100663296
install -m 0644 "$work/native.img" "$out"
stat -c 'preflight image bytes=%s path=%n' "$out"
sha256sum "$out"
