#!/bin/bash
set -euo pipefail
umask 077
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
host=/mnt/d/capture/test-182-ack-ufs-payloads
avb=/mnt/d/capture/test-180-ack-ufs-readonly/avbtool-a16.py
sources=/mnt/d/TB371FC-6.18-工程归档/05-共享镜像与构建输入/ACK-6.18系列/Codex-Dot/test-172-ack-usb-only/构建产物/images
key_dir=$(mktemp -d /var/tmp/tb371fc-ufs-signing.XXXXXX)
test "$(sha256sum "$sources/system.raw" | cut -d ' ' -f 1)" = 95c67d3bc20dfccf430e9f8dd869547a56966e1a35bdc19fdc3c60d38498fc21
test "$(sha256sum "$sources/vendor.raw" | cut -d ' ' -f 1)" = 84e3f26efc3ea894cff9e0fc2233ccc85fb1e284aa4d29bb70b617120d7ba021
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:4096 -out "$key_dir/key.pem" 2>"$key_dir/gen.log"
openssl pkey -in "$key_dir/key.pem" -pubout -out "$host/ufs-payload-check.pub.pem"
sha256sum "$avb" > "$host/avbtool.sha256"
bash "$repo/tools/ack-workflow/build-ufs-avb-payloads.sh" "$avb" "$key_dir/key.pem" \
  "$repo/evidence/android/ufs-native-173-liblp.json" "$sources/system.raw" "$sources/vendor.raw" "$host/images"
(cd "$host/images"; sha256sum -c SHA256SUMS)
python3 -B "$avb" verify_image --image "$host/images/ufs-payload-check.img" --key "$host/ufs-payload-check.pub.pem"
stat -c '%n %s' "$host/images/"*.img

