#!/bin/bash
set -euo pipefail
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
dst=/mnt/d/capture/test-189-ack-recovery-dtbo
baseline=/var/tmp/tb371fc-183-fdt-compare.gYXLHF
mkbootimg=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
args=/mnt/d/capture/test-177-ack-dsi-150s/cmdline
work=$(mktemp -d /var/tmp/tb371fc-189-ack-recovery-dtbo.XXXXXX)
cd "$work"
orig=/mnt/d/capture/test-183-ack-direct-ufs-probe
(cd "$orig"; sha256sum -c recovery.sha256)
python3 -B "$dst/build-empty-dtbo.py" "$baseline/original/recovery_dtbo" "$work/empty-recovery.dtbo"
for dtbo in "$work"/safe-*.dtbo; do
    fdtoverlay -i "$baseline/direct/dtb" -o "$work/overlay.dtb" "$dtbo"
    dtc -q -I dtb -O dts -s "$baseline/direct/dtb" -o before.dts
    dtc -q -I dtb -O dts -s "$work/overlay.dtb" -o after.dts
    cmp before.dts after.dts
done
python3 -B "$mkbootimg/mkbootimg.py" \
    --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 \
    --os_version 99.87.36 --os_patch_level 2099-12 \
    --cmdline "$(cat "$args")" --kernel "$baseline/direct/kernel" --ramdisk "$baseline/direct/ramdisk" \
    --recovery_dtbo "$work/empty-recovery.dtbo" --dtb "$baseline/direct/dtb" --output "$work/test-189.img"
python3 -B "$mkbootimg/unpack_bootimg.py" --boot_img "$work/test-189.img" --out "$work/readback" > "$dst/unpack.log"
grep -E 'boot image header version|command line args|recovery dtbo size' "$dst/unpack.log"
for part in kernel ramdisk dtb; do
    cmp "$work/readback/$part" "$baseline/direct/$part"
done
cmp "$work/readback/recovery_dtbo" "$work/empty-recovery.dtbo"
cmp <(grep -E '^(additional )?command line args' "$orig/unpack.log") <(grep -E '^(additional )?command line args' "$dst/unpack.log")
test "$(stat -c %s "$work/test-189.img")" -le 104857600
install -m0644 "$work/test-189.img" "$dst/test-189.img"
install -m0644 "$work/empty-recovery.dtbo" "$dst/empty-recovery.dtbo"
(cd "$dst"; sha256sum test-189.img empty-recovery.dtbo > SHA256SUMS)
python3 -B "$repo/scripts/inspect-boot-v2.py" "$dst/test-189.img" > "$dst/inspect.json"
