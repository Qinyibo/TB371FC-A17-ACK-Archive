#!/bin/bash
set -euo pipefail
dst=/mnt/d/capture/test-186-ufs-recovery-audit
boot=/mnt/d/capture/test-185-ack-ufs-data-preflight/native-boot/boot.img
old=/mnt/d/capture/test-182-ack-ufs-payloads
avb=/mnt/d/capture/test-180-ack-ufs-readonly/avbtool-a16.py
key=/var/tmp/tb371fc-ufs-signing.3dTb2H/key.pem
cd "$dst"
sha256sum -c erofs-before-avb.sha256
for name in system vendor; do
    case "$name" in
        system) capacity=9932111872;;
        vendor) capacity=899739648;;
    esac
    test ! -e "$name.img"
    mv -- "$name.erofs" "$name.img"
    bytes=$(stat -c %s "$name.img")
    before=$(sha256sum "$name.img" | cut -d ' ' -f1)
    python3 -B "$avb" add_hashtree_footer --image "$name.img" --partition_name "$name" \
        --partition_size "$capacity" --hash_algorithm sha256 --do_not_generate_fec \
        --do_not_append_vbmeta_image --output_vbmeta_image "$name-descriptor.img"
    test "$(head -c "$bytes" "$name.img" | sha256sum | cut -d ' ' -f1)" = "$before"
done
test "$(sha256sum "$boot" | cut -d ' ' -f1)" = f219047f141406d9e7742b558aab0bdc7e7c6901d1aefa0efb4a561442fbabec
python3 -B "$avb" make_vbmeta_image --output vbmeta_system.img \
    --algorithm SHA256_RSA4096 --key "$key" --rollback_index_location 2 --rollback_index 1730764800 \
    --include_descriptors_from_image system-descriptor.img
python3 -B "$avb" make_vbmeta_image --output ufs-vold-check.img \
    --algorithm SHA256_RSA4096 --key "$key" \
    --include_descriptors_from_image vendor-descriptor.img \
    --include_descriptors_from_image /mnt/d/capture/test-185-ack-ufs-data-preflight/boot-descriptor.img \
    --chain_partition "vbmeta_system:2:$old/images/ufs-chain-public.bin"
work=$(mktemp -d /var/tmp/tb371fc-ufs-vold-check.XXXXXX)
trap 'rm -rf -- "$work"' EXIT
ln -s "$boot" "$dst/"{system.img,vendor.img,ufs-vold-check.img,vbmeta_system.img} "$work/"
python3 -B "$avb" verify_image --image "$work/ufs-vold-check.img" \
    --key "$old/ufs-payload-check.pub.pem" --follow_chain_partitions \
    --expected_chain_partition "vbmeta_system:2:$old/images/ufs-chain-public.bin"
sha256sum system.img vendor.img ufs-vold-check.img vbmeta_system.img native-fstab.qcom init.tb371fc-native.rc > SHA256SUMS
sha256sum -c SHA256SUMS
stat -c '%s %n' system.img vendor.img
