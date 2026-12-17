#!/bin/bash
set -euo pipefail
src=/mnt/d/capture/test-220-ack-fbe-scratch-data
dst=/mnt/d/capture/test-221-ack-fbe-scratch-misc
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
tools=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
gen=/var/tmp/ack-61865-build/out/usr/gen_init_cpio
work=$(mktemp -d /var/tmp/tb371fc-221.XXXXXX)
cd "$work"
(cd "$src"; sha256sum -c SHA256SUMS)
python3 -B "$tools/unpack_bootimg.py" --boot_img "$src/test-220.img" --out base > base.header
python3 -B "$tools/unpack_bootimg.py" --boot_img /mnt/d/capture/test-190-ack-direct-ufs-probe/test-190.img --out legacy >/dev/null
mkdir initroot verified
(cd initroot; gzip -dc ../base/ramdisk | cpio --quiet -idm --no-absolute-filenames init bin/tb371fc-scratch-data)
aarch64-linux-gnu-gcc -O2 -static -s -Wall -Wextra -Werror "$repo/tools/ack-workflow/create-scratch-fbe-data.c" -o scratch-data
cmp scratch-data initroot/bin/tb371fc-scratch-data
cp base/dtb stage.dtb
misc=/firmware/android/fstab/misc
fdtput -c stage.dtb "$misc"
for property in fsmgr_flags mnt_flags type dev; do
    fdtput -ts stage.dtb "$misc" "$property" "$(fdtget -ts legacy/dtb "$misc" "$property")"
done
test "$(fdtget -ts stage.dtb "$misc" dev)" = /dev/block/loop3
test "$(fdtget -ts stage.dtb "$misc" type)" = emmc
test "$(fdtget -tx stage.dtb /soc@0/pinctrl@f100000 gpio-reserved-ranges)" = '1c 4'
test "$(fdtget -tx stage.dtb /soc@0/pinctrl@f100000 wakeup-parent)" = "$(fdtget -tx base/dtb /soc@0/pinctrl@f100000 wakeup-parent)"
truncate -s 65536 misc.img
python3 -B - <<'PY'
from pathlib import Path
source = Path("initroot/init").read_text()
anchor = 'log "TB371FC_NATIVE_SCRATCH_DATA dev=loop6 backing=$data_backing ro=$data_ro sectors=$data_sectors"\n'
assert source.count(anchor) == 1
setup = r"""
scratch_misc=/tb371fc-test-misc.img
misc_loop=/sys/class/block/loop3
[ -r "$misc_loop/dev" ] || stop 'scratch misc loop unavailable'
[ ! -e "$misc_loop/loop/backing_file" ] || stop 'scratch misc loop busy'
IFS=: read -r misc_major misc_minor < "$misc_loop/dev" || stop 'scratch misc dev number unavailable'
[ "$misc_major" = 7 ] || stop 'scratch misc device is not in loop major'
"$bb" mknod -m 0600 /dev/tb371fc-misc-loop b "$misc_major" "$misc_minor" || stop 'scratch misc mknod failed'
"$bb" losetup /dev/tb371fc-misc-loop "$scratch_misc" || stop 'scratch misc attach failed'
read -r misc_backing < "$misc_loop/loop/backing_file" || stop 'scratch misc backing unavailable'
read -r misc_ro < "$misc_loop/ro" || stop 'scratch misc mode unavailable'
read -r misc_sectors < "$misc_loop/size" || stop 'scratch misc capacity unavailable'
[ "$misc_backing" = "$scratch_misc" ] && [ "$misc_ro" = 0 ] && [ "$misc_sectors" = 128 ] || stop 'scratch misc identity mismatch'
log "TB371FC_NATIVE_SCRATCH_MISC dev=loop3 backing=$misc_backing ro=$misc_ro sectors=$misc_sectors"
"""
Path("init").write_text(source.replace(anchor, anchor+setup))
PY
sh -n init
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" base/ramdisk "$gen" ramdisk.gz \
    --replace init=init --replace tb371fc-test-misc.img=misc.img
cmdline=$(sed -n 's/^command line args: //p' base.header)
python3 -B "$tools/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel base/kernel --dtb stage.dtb --ramdisk ramdisk.gz --cmdline "$cmdline" --output test-221.img
python3 -B "$tools/unpack_bootimg.py" --boot_img test-221.img --out readback > "$dst/unpack.log"
cmp base/kernel readback/kernel
cmp stage.dtb readback/dtb
cmp ramdisk.gz readback/ramdisk
diff -u <(sed '/^ramdisk size:/d; /^dtb size:/d' base.header) <(sed '/^ramdisk size:/d; /^dtb size:/d' "$dst/unpack.log")
(cd verified; gzip -dc ../readback/ramdisk | cpio --quiet -idm --no-absolute-filenames init tb371fc-test-misc.img)
cmp misc.img verified/tb371fc-test-misc.img
cmp init verified/init
diff -u <(dtc -q -s -I dtb -O dts base/dtb) <(dtc -q -s -I dtb -O dts readback/dtb) > "$dst/dtb.diff" || test "$?" = 1
test "$(stat -c %s test-221.img)" -le 104857600
install -m0644 test-221.img "$dst"
(cd "$dst"; sha256sum test-221.img > SHA256SUMS; sha256sum -c SHA256SUMS; cat SHA256SUMS)
