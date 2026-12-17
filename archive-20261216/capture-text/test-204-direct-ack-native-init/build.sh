#!/bin/bash
set -euo pipefail
dst=/mnt/d/capture/test-204-direct-ack-native-init
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
seed=/mnt/d/capture/test-190-ack-direct-ufs-probe
base=/mnt/d/capture/test-200-ack-short-cmdline-normal
aosp=/mnt/d/capture/test-184-ack-ufs-fbe
tools=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
gen=/var/tmp/ack-61865-build/out/usr/gen_init_cpio
work=$(mktemp -d /var/tmp/tb371fc-204-direct-ack.XXXXXX)
cd "$work"
(cd "$seed"; sha256sum -c SHA256SUMS)
(cd "$base"; sha256sum -c SHA256SUMS)
(cd "$aosp"; sha256sum -c ramdisk.sha256)
python3 -B "$tools/unpack_bootimg.py" --boot_img "$seed/test-190.img" --out seed > seed.header
mkdir input
(cd input; gzip -dc ../seed/ramdisk | cpio --quiet -idm --no-absolute-filenames init)
bash "$repo/tools/ack-workflow/set-ufs-first-stage-fstab.sh" "$work/seed/dtb" "$work/ufs"
cp input/init init
python3 -B - "$base/unpack.log" <<'PY'
from pathlib import Path
import sys
init = Path("init")
source = init.read_text()
anchor = 'if "$bb" timeout -s KILL 60 "$bb" sh /bin/tb371fc-probe-ro-ufs'
assert source.count(anchor) == 1
source = source.split(anchor)[0]
source += r'''
log "native first-stage device=$("$bb" readlink -f /sys/class/block/sda)"
log 'TB371FC_NATIVE_FIRSTSTAGE_HANDOFF Android init with UFS read-only'
exec /bin/tb371fc-android-guard handoff
'''
init.write_text(source)
report = Path(sys.argv[1]).read_text()
cmd, = [line.removeprefix("command line args: ") for line in report.splitlines()
        if line.startswith("command line args: ")]
dropped = ("androidboot.tb371fc_boot_probe", "printk.devkmsg", "loglevel=7", "androidboot.tb371fc_usb_adb")
args = [arg for arg in cmd.split() if not any(arg == p or arg.startswith(p+"=") for p in dropped)]
args += ["androidboot.boot_devices=soc@0/1d84000.ufshc", "androidboot.verifiedbootstate=orange"]
cmd = " ".join(args)
assert len(cmd) <= 511, (len(cmd), cmd)
Path("cmdline").write_text(cmd)
PY
sh -n init
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" seed/ramdisk "$gen" ramdisk.cpio.gz \
    --replace init=init --replace "android-init=$aosp/aosp-android16-init-first-stage" \
    --replace fstab.tb371fc=ufs/fstab.tb371fc
python3 -B "$tools/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel seed/kernel --dtb ufs/board.dtb --ramdisk ramdisk.cpio.gz \
    --cmdline "$(cat cmdline)" --output test-204.img
python3 -B "$tools/unpack_bootimg.py" --boot_img test-204.img --out readback > "$dst/unpack.log"
cmp seed/kernel readback/kernel
cmp ufs/board.dtb readback/dtb
test "$(sed -n 's/^command line args: //p' "$dst/unpack.log")" = "$(cat cmdline)"
test "$(fdtget -tx readback/dtb /soc@0/pinctrl@f100000 gpio-reserved-ranges)" = '1c 4'
test -n "$(fdtget -tx readback/dtb /soc@0/pinctrl@f100000 wakeup-parent)"
mkdir checked
(cd checked; gzip -dc ../readback/ramdisk | cpio --quiet -idm --no-absolute-filenames init android-init fstab.tb371fc)
cmp checked/init init
cmp checked/android-init "$aosp/aosp-android16-init-first-stage"
cmp checked/fstab.tb371fc ufs/fstab.tb371fc
test "$(stat -c %s test-204.img)" -le 104857600
install -m0644 test-204.img "$dst/test-204.img"
install -m0644 init "$dst/init"
install -m0644 ufs/fstab.tb371fc "$dst/fstab.tb371fc"
(cd "$dst"; sha256sum test-204.img > SHA256SUMS)
python3 -B "$repo/scripts/inspect-boot-v2.py" "$dst/test-204.img" > "$dst/inspect.json"
