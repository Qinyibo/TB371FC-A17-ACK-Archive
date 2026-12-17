#!/bin/bash
set -euo pipefail
root=/mnt/d/TB371FC-6.18-工程归档/05-共享镜像与构建输入/ACK-6.18系列/Codex-Dot/test-172-ack-usb-only/构建产物/images
tmp=$(mktemp -d /var/tmp/tb371fc-native-mounts.XXXXXX)
mkdir "$tmp/system" "$tmp/vendor"
trap 'mountpoint -q "$tmp/vendor" && umount "$tmp/vendor"; mountpoint -q "$tmp/system" && umount "$tmp/system"; rmdir "$tmp/vendor" "$tmp/system" "$tmp"; true' EXIT
mount -o ro,loop -t erofs "$root/system.raw" "$tmp/system"
mount -o ro,loop -t erofs "$root/vendor.raw" "$tmp/vendor"
for base in system vendor; do
    cd "$tmp/$base"
    printf '%s top-level mount paths\n' "$base"
    for p in product system_ext odm vendor system/{product,system_ext,odm,vendor}; do
        if [ -L "$p" ]; then
            printf '%s -> %s\n' "$p" "$(readlink "$p")"
        elif [ -d "$p" ]; then
            printf '%s directory entries=%s\n' "$p" "$(find "$p" -mindepth 1 -maxdepth 1 | wc -l)"
        fi
    done
done
cd /

