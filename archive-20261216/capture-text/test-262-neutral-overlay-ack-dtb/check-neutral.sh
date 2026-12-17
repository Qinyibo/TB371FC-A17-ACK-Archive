set -e
cd /mnt/d/capture/test-262-neutral-overlay-ack-dtb
base=/mnt/d/capture/test-260-ack-dtb-only/ack-0.dtb
dtc -q -I dtb -O dts -s "$base" -o base.dts
for f in neutral-*.dtbo; do
    fdtoverlay -i "$base" -o merged.dtb "$f"
    dtc -q -I dtb -O dts -s merged.dtb -o merged.dts
    cmp base.dts merged.dts
done
echo 'All 14 neutral entries apply to the exact 260 ACK DTB with no semantic change.'