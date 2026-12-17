#!/usr/bin/env bash
set -euo pipefail
d=/mnt/d/capture/test-255-ufs-wlan
base=/mnt/d/capture/test-254-ufs-touch/test-254.img
mk=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
w=$(mktemp -d /var/tmp/tb371fc-255-wlan.XXXXXX)
cd "$w"
printf '%s\n' "$w" > "$d/work-path"
printf '%s  %s\n' 4e4e4bc5a4e62dfdf3a52906d5ff63cddbaa08e6d1c65804ff6f74c564312de4 "$base" | sha256sum -c
python3 -B "$mk/unpack_bootimg.py" --boot_img "$base" --out old > before.header
for node in /soc@0/pcie@1c00000 /soc@0/phy@1c06000 /soc@0/pcie@1c00000/pcie@0/wifi@0 /qca6390-pmu; do
    printf '%s ' "$node"
    fdtget -ts -d okay old/dtb "$node" status
done
mkdir -p old/tree
gzip -dc old/ramdisk | (cd old/tree; cpio --quiet -idm --no-absolute-filenames)
cat old/tree/bin/tb371fc-wlan/modules.load
find old/tree/lib/firmware -type f | sort
find /var/tmp/tb371fc-ack-wlan.Xtz2yt /var/tmp/tb371fc-ack-wlan-michael.oaH8wY -type f \( -name 'board-2.bin' -o -name 'amss.bin' -o -name 'm3.bin' \) -print 2>/dev/null | head -n 20
