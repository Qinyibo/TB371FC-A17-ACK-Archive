#!/bin/bash
set -euo pipefail
archive=/mnt/d/TB371FC-6.18-工程归档/05-共享镜像与构建输入/ACK-6.18系列/Codex-Dot/test-172-ack-usb-only/构建产物/images
tmp=$(mktemp -d /var/tmp/tb371fc-data-1g.XXXXXX)
printf 'working directory %s\n' "$tmp"
src=$archive/data.gz.nbd
test "$(sha256sum "$src" | cut -d ' ' -f 1)" = fea9551f136d220c75da1f711cc8fad69e2a4207eaf214eac3ccf9c38c784928
head -c 158011760 "$src" | gzip -dc | dd of="$tmp/data.raw" bs=1048576 conv=sparse status=none
test "$(sha256sum "$tmp/data.raw" | cut -d ' ' -f 1)" = 67bb43eeee88ce85f06e042accc80486666cc74f7973325c6794da5bf4235707
e2fsck -fn "$tmp/data.raw"
resize2fs -P "$tmp/data.raw"
resize2fs "$tmp/data.raw" 1G
e2fsck -fn "$tmp/data.raw"
test "$(stat -c %s "$tmp/data.raw")" -eq 1073741824
tune2fs -l "$tmp/data.raw" | grep -E '^(Block count|Free blocks|Block size):'
gzip -n -1 -c "$tmp/data.raw" > "$tmp/data.gz"
stat -c '%s %n' "$tmp/data.raw" "$tmp/data.gz"
sha256sum "$tmp/data.raw" "$tmp/data.gz"