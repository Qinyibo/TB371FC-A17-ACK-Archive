#!/bin/bash
set -euo pipefail
folder=/mnt/d/capture/test-206-direct-ack-vbmeta-uevents
mk=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
scratch=$(mktemp -d /var/tmp/tb371fc-206-init-audit.XXXXXX)
(cd "$folder"; sha256sum -c SHA256SUMS)
python3 -B "$mk/unpack_bootimg.py" --boot_img "$folder/test-206.img" --out "$scratch" >/dev/null
(cd "$scratch"; gzip -dc ramdisk | cpio --quiet -idm --no-absolute-filenames init)
sed -n '1,135p' "$scratch/init"
