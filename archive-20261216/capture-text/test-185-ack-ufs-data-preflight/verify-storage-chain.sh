#!/bin/bash
set -euo pipefail
dst=/mnt/d/capture/test-185-ack-ufs-data-preflight
old=/mnt/d/capture/test-182-ack-ufs-payloads/images
avb=/mnt/d/capture/test-180-ack-ufs-readonly/avbtool-a16.py
key=/var/tmp/tb371fc-ufs-signing.3dTb2H/key.pem
cd "$dst"
sha256sum -c SHA256SUMS
test ! -e vendor.img
test ! -e ufs-storage-check.img
mv -- vendor.erofs vendor.img
vendor_bytes=$(stat -c %s vendor.img)
vendor_hash=$(sha256sum vendor.img | cut -d ' ' -f1)
boot="$dst/native-boot/boot.img"
boot_hash=$(sha256sum "$boot" | cut -d ' ' -f1)
python3 -B "$avb" add_hashtree_footer --image vendor.img --partition_name vendor \
    --partition_size 899739648 --hash_algorithm sha256 --do_not_generate_fec \
    --do_not_append_vbmeta_image --output_vbmeta_image vendor-descriptor.img
test "$(head -c "$vendor_bytes" vendor.img | sha256sum | cut -d ' ' -f1)" = "$vendor_hash"
python3 -B "$avb" add_hash_footer --image "$boot" --partition_name boot \
    --partition_size 100663296 --hash_algorithm sha256 --do_not_append_vbmeta_image \
    --output_vbmeta_image boot-descriptor.img
test "$(sha256sum "$boot" | cut -d ' ' -f1)" = "$boot_hash"
python3 -B "$avb" make_vbmeta_image --output ufs-storage-check.img \
    --algorithm SHA256_RSA4096 --key "$key" \
    --include_descriptors_from_image boot-descriptor.img \
    --include_descriptors_from_image vendor-descriptor.img \
    --chain_partition "vbmeta_system:1:$old/ufs-chain-public.bin"
work=$(mktemp -d /var/tmp/tb371fc-ufs-storage-check.XXXXXX)
trap 'rm -rf -- "$work"' EXIT
ln -s "$boot" "$dst/"{vendor.img,ufs-storage-check.img} "$old/"{system.img,vbmeta_system.img} "$work/"
python3 -B "$avb" verify_image --image "$work/ufs-storage-check.img" \
    --key /mnt/d/capture/test-182-ack-ufs-payloads/ufs-payload-check.pub.pem \
    --follow_chain_partitions --expected_chain_partition "vbmeta_system:1:$old/ufs-chain-public.bin"
sha256sum vendor.img native-boot/boot.img ufs-storage-check.img > image.sha256
sha256sum -c image.sha256
stat -c '%s %n' vendor.img native-boot/boot.img
