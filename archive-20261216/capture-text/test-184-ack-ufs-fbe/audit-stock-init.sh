#!/bin/bash
set -euo pipefail
dst=/mnt/d/capture/test-184-ack-ufs-fbe
stock=/mnt/d/TB371FC-release/.patch_cache_v142/boot_a-kb53-ksu33055.img
mkbootimg=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
work=$(mktemp -d /var/tmp/tb371fc-stock-first-init.XXXXXX)
printf 'inspection directory: %s\n' "$work"
test "$(sha256sum "$stock" | cut -d ' ' -f1)" = 6f77311bff0f41c2e07e0d377c55c9601f8f3c805813dc2f755a1f2a106d089e
python3 -B "$mkbootimg/unpack_bootimg.py" --boot_img "$stock" --out "$work" | tee "$dst/stock-boot-header.txt"
type=$(file -b "$work/ramdisk")
printf 'ramdisk: %s\n' "$type"
case "$type" in
    *gzip*) gzip -dc "$work/ramdisk" > "$work/stock.cpio";;
    *LZ4*) lz4 -dc "$work/ramdisk" > "$work/stock.cpio";;
    *) exit 2;;
esac
cpio --quiet -it < "$work/stock.cpio" > "$work/stock.lst"
grep -E '(^|/)(init|fstab[^/]*)$' "$work/stock.lst" | head -30
mkdir "$work/extract"
(cd "$work/extract"; cpio --quiet --no-absolute-filenames -idm init first_stage_ramdisk/init < "$work/stock.cpio")
for f in "$work/extract/init" "$work/extract/first_stage_ramdisk/init"; do
    if [ -f "$f" ] && [ ! -L "$f" ]; then
        file "$f"
        sha256sum "$f"
        readelf -l "$f" | grep -E 'INTERP|interpreter' || true
        strings "$f" | grep -E -m 12 'androidboot\.boot_(devices|device)|first_stage_ramdisk|logical partition|selinux_setup|device_init' || true
    fi
done
