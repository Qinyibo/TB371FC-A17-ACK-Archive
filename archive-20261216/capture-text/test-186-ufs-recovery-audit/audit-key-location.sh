#!/bin/bash
set -euo pipefail
system=/mnt/d/capture/test-182-ack-ufs-payloads/images/system.img
vendor=/mnt/d/capture/test-185-ack-ufs-data-preflight/vendor.img
work=$(mktemp -d /var/tmp/tb371fc-metadata-policy.XXXXXX)
mkdir "$work"/{system,vendor}
cleanup() {
    for tree in vendor system; do
        if mountpoint -q "$work/$tree"; then umount "$work/$tree"; fi
    done
    rmdir "$work"/{vendor,system} "$work"
}
trap cleanup EXIT
mount -o ro,loop -t erofs "$system" "$work/system"
mount -o ro,loop -t erofs "$vendor" "$work/vendor"
for tree in "$work/system/system/etc/selinux" "$work/vendor/etc/selinux"; do
    grep -nHE '/metadata(/|[[:space:](])|vold_metadata_file' "$tree"/*file_contexts 2>/dev/null || true
done
grep -nE 'metadata_encryption|keydirectory' "$work/vendor/etc/fstab.qcom"
