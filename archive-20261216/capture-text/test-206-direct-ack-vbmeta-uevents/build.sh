#!/bin/bash
set -euo pipefail
dst=/mnt/d/capture/test-206-direct-ack-vbmeta-uevents
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
baseline=/mnt/d/capture/test-205-direct-first-stage-kmsg
tools=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
work=$(mktemp -d /var/tmp/tb371fc-206-uevents.XXXXXX)
cd "$work"
(cd "$baseline"; sha256sum -c SHA256SUMS)
python3 -B "$tools/unpack_bootimg.py" --boot_img "$baseline/test-205.img" --out baseline > baseline.header
cp baseline/dtb next.dtb
node=/firmware/android/vbmeta
before=$(fdtget -ts next.dtb "$node" parts 2>/dev/null || :)
printf 'previous vbmeta parts %s\n' "$before"
case "$before" in
    ''|vbmeta_system) ;;
    *) echo 'Unexpected vbmeta parts'; exit 1 ;;
esac
fdtput -p -ts next.dtb "$node" parts vbmeta,vbmeta_system,boot
test "$(fdtget -ts next.dtb "$node" parts)" = vbmeta,vbmeta_system,boot
test "$(fdtget -tx next.dtb /soc@0/pinctrl@f100000 gpio-reserved-ranges)" = '1c 4'
test "$(fdtget -tx next.dtb /soc@0/pinctrl@f100000 wakeup-parent)" = "$(fdtget -tx baseline/dtb /soc@0/pinctrl@f100000 wakeup-parent)"
cmdline=$(sed -n 's/^command line args: //p' baseline.header)
test -z "$(sed -n 's/^additional command line args: //p' baseline.header)"
python3 -B "$tools/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel baseline/kernel --dtb next.dtb --ramdisk baseline/ramdisk \
    --cmdline "$cmdline" --output test-206.img
python3 -B "$tools/unpack_bootimg.py" --boot_img test-206.img --out readback > "$dst/unpack.log"
for part in kernel ramdisk; do cmp "baseline/$part" "readback/$part"; done
cmp next.dtb readback/dtb
test "$(sed -n 's/^command line args: //p' "$dst/unpack.log")" = "$cmdline"
install -m0644 test-206.img "$dst/test-206.img"
(cd "$dst"; sha256sum test-206.img > SHA256SUMS)
python3 -B "$repo/scripts/inspect-boot-v2.py" "$dst/test-206.img" > "$dst/inspect.json"
