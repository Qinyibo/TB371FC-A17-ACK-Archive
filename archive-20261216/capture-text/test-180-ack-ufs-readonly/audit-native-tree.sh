#!/bin/bash
set -euo pipefail
root=/mnt/d/TB371FC-6.18-工程归档/05-共享镜像与构建输入/ACK-6.18系列/Codex-Dot/test-172-ack-usb-only/构建产物/images
tmp=$(mktemp -d /var/tmp/tb371fc-native-tree.XXXXXX)
mkdir "$tmp/system" "$tmp/vendor"
trap 'mountpoint -q "$tmp/vendor" && umount "$tmp/vendor"; mountpoint -q "$tmp/system" && umount "$tmp/system"; rmdir "$tmp/vendor" "$tmp/system" "$tmp"; true' EXIT
test "$(sha256sum "$root/system.raw" | cut -d ' ' -f 1)" = 95c67d3bc20dfccf430e9f8dd869547a56966e1a35bdc19fdc3c60d38498fc21
test "$(sha256sum "$root/vendor.raw" | cut -d ' ' -f 1)" = 84e3f26efc3ea894cff9e0fc2233ccc85fb1e284aa4d29bb70b617120d7ba021
mount -o ro,loop -t erofs "$root/system.raw" "$tmp/system"
mount -o ro,loop -t erofs "$root/vendor.raw" "$tmp/vendor"
for p in "$tmp/system/" "$tmp/system/system/"{product,system_ext,vendor,odm} "$tmp/vendor/"; do
    if [ -L "$p" ]; then
        printf '%s -> %s\n' "$p" "$(readlink "$p")"
    elif [ -d "$p" ]; then
        printf '%s: root entries %s\n' "$p" "$(find "$p" -mindepth 1 -maxdepth 1 | wc -l)"
    fi
done
find "$tmp/vendor/etc" -maxdepth 2 -name 'fstab*' -type f -print
grep -H -v -E '^[[:space:]]*(#|$)' "$tmp/vendor/etc"/fstab* 2>/dev/null | sed "s@$tmp/vendor@@g" | head -30 || :

