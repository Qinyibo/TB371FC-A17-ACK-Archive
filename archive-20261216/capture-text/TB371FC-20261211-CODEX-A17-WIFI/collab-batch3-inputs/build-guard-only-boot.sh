#!/usr/bin/env bash
set -euo pipefail

capture=/mnt/d/capture/TB371FC-20261211-CODEX-A17-WIFI
base="$capture/native-audio/boot_a_RC12-native-qs-capture-v2.img"
dest="$capture/collab-batch3-inputs/boot_a_RC12-ion-heap-guard.img"
host=/mnt/aosp17/aosp17-qpr2-work/out/host/linux-x86/bin
guarded=/var/tmp/tb371fc-sync-1207-build/fp-src/tb371fc_qseecom_compat.ko
test ! -e "$dest"
printf '%s  %s\n' 3518a784260fb3532c859fb7ca943e1001343971fb49906e822141ec368afb96 "$base" \
    ed7f3b4a72819f73c9480b27c1d6cee67b7f20a70203a2e46614ef7a96b9a4f1 "$guarded" | sha256sum -c

work=$(mktemp -d /var/tmp/tb371fc-heap-guard-boot.XXXXXX)
"$host/unpack_bootimg" --boot_img "$base" --out "$work/base" > "$work/header"
mkdir "$work/root"
gzip -dc "$work/base/ramdisk" | cpio -it --quiet > "$work/catalog"
if grep -E '^/|(^|/)\.\.(/|$)' "$work/catalog"; then
    echo 'Unsafe boot ramdisk path' >&2
    exit 1
fi
(cd "$work/root"; gzip -dc "$work/base/ramdisk" | cpio -idm --quiet --no-absolute-filenames)
target="$work/root/bin/tb371fc-subsys/tb371fc_qseecom_compat.ko"
printf '%s  %s\n' 0b1c006b60d1dd00f3937a8169e2a83ce72cb75dcf52ec8a1b3be92cb08c8402 "$target" | sha256sum -c
test "$(modinfo -F vermagic "$guarded")" = "$(modinfo -F vermagic "$target")"
install -m 0644 -T "$guarded" "$target"

args=$(sed -n 's/^command line args: //p' "$work/header")
test -n "$args"
(cd "$work/root"; find . -print0 | LC_ALL=C sort -z | cpio --null --quiet -H newc -o | gzip -n -9) > "$work/ramdisk"
"$host/mkbootimg" --header_version 2 --kernel "$work/base/kernel" --ramdisk "$work/ramdisk" \
    --dtb "$work/base/dtb" --base 0 --kernel_offset 0x8000 --ramdisk_offset 0x1000000 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --pagesize 4096 --os_version 11.0.0 \
    --os_patch_level 2026-10 --cmdline "$args" -o "$work/guarded.img"
"$host/unpack_bootimg" --boot_img "$work/guarded.img" --out "$work/check"
cmp "$work/base/kernel" "$work/check/kernel"
cmp "$work/base/dtb" "$work/check/dtb"
cmp "$work/ramdisk" "$work/check/ramdisk"
test "$(stat -c %s "$work/guarded.img")" -le 100663296
install -m 0644 "$work/guarded.img" "$dest"
stat -c '%s %n' "$dest"
sha256sum "$dest"
