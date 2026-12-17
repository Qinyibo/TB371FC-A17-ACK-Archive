#!/bin/bash
set -euo pipefail
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-dot-182-ufs-readonly
old=/var/tmp/tb371fc-ack-dsi-150s.DcU43w
build=/var/tmp/ack-61865-build/out
stock=/var/tmp/tb371fc-overnight-20261128
mkbootimg=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
sysroot=/var/tmp/tb371fc-r108-kexec-recovery/arm64-kexec-tools/sysroot
host=/mnt/d/capture/dot-182-fastboot-stability
stage=$old/stage1/payload
work=$(mktemp -d /var/tmp/tb371fc-ack-ufs-readonly.XXXXXX)
printf 'work=%s\n' "$work"
test "$(sha256sum "$old/tb371fc-android16-firststage.img" | cut -d ' ' -f 1)" = cd5acb26e2155c33affdfdac597602b1230b582fd1272708eb116539d0a89ba0
(cd "$stage"; sha256sum -c SHA256SUMS)
mkdir "$work/payload" "$work/inputs"
cp "$stage/"{Image,board.dtb,cmdline} "$work/payload/"
cp "$old/payload/memory-audit.json" "$work/payload/"
(cd "$work/inputs"; gzip -dc "$stage/initramfs.cpio.gz" | cpio --quiet -idm --no-absolute-filenames init)
python3 -B - "$work/inputs/init" <<'PY'
from pathlib import Path
import sys
init = Path(sys.argv[1])
text = init.read_text()
start = 'ncm_function=$gadget/functions/ncm.usb0\n'
end = 'write_attribute "$gadget/UDC"'
cut = "sd_report()\n"
wait_start = 'while :; do\n    if read -r state < "$udc/state"'
wait_end = '"$bb" stty -F /dev/ttyGS0 raw -echo -ixon -ixoff'
assert all(text.count(s) == 1 for s in (start, cut))
assert end in text.split(start, 1)[1]
text = text.split(cut, 1)[0]
assert all(text.count(s) == 1 for s in (end, wait_start, wait_end))
before, segment = text.split(start, 1)
text = before + end + segment.split(end, 1)[1]
text = text.split(cut, 1)[0]
before, segment = text.split(wait_start, 1)
wait, after = segment.split(wait_end, 1)
wait = "remaining=35\nwhile [ \"$remaining\" -gt 0 ]; do\n    if read -r state < \"$udc/state\"" + wait
anchor = '    "$bb" sleep 1\ndone\n\n'
assert wait.count(anchor) == 1
wait = wait.replace(anchor, '    "$bb" sleep 1\n    remaining=$((remaining - 1))\ndone\n')
text = before + wait + '[ "$remaining" -gt 0 ] || abort_transfer "CDC capture unavailable"\n' + wait_end + after
assert text.count('/bin/tb371fc-android-guard prepare') == 1
init.write_text(text + '''
if "$bb" timeout -s KILL 60 "$bb" sh /bin/tb371fc-probe-ro-ufs > /dev/kmsg 2>&1; then
    log 'UFS read-only probe completed'
else
    log 'UFS read-only probe failed'
fi
"$bb" sleep 2
abort_transfer 'Returning from UFS recovery probe'
''')
PY
sh -n "$work/inputs/init"
sh -n "$repo/tools/ack-workflow/probe-ro-ufs.sh"
aarch64-linux-gnu-gcc -O2 -Wall -Wextra -Werror -static -o "$work/ro-loop" "$repo/tools/ack-workflow/ufs-ro-loop.c"
readelf -h "$work/ro-loop" | grep -F AArch64
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" "$stage/initramfs.cpio.gz" "$build/usr/gen_init_cpio" "$work/payload/initramfs.cpio.gz" \
    --replace "init=$work/inputs/init" \
    --add-executable "bin/tb371fc-probe-ro-ufs=$repo/tools/ack-workflow/probe-ro-ufs.sh" \
    --add-executable "bin/tb371fc-ro-loop=$work/ro-loop"
(cd "$work/payload"; sha256sum Image board.dtb initramfs.cpio.gz cmdline > SHA256SUMS)
TB371FC_SOURCE_DISPLAY=tianma bash "$repo/scripts/build-tb371fc-r108-recovery-load-check.sh" --source-handoff \
  --reboot-helper "$old/stage1/bin/tb371fc-reboot" \
  "$old/unpacked/kernel" "$stock/recovery-backup.img" "$stock/probe-base/s1/bin/busybox" \
  "$build/usr/gen_init_cpio" "$mkbootimg" "$sysroot" "$work/payload" \
  "$work/tb371fc-android16-firststage.img" > "$work/pack.log" 2>&1 || { tail -30 "$work/pack.log"; exit 1; }
python3 -B "$mkbootimg/unpack_bootimg.py" --boot_img "$work/tb371fc-android16-firststage.img" \
  --out "$work/unpacked" > "$work/unpack.log"
grep -F 'boot image header version: 2' "$work/unpack.log"
for f in kernel dtb recovery_dtbo; do cmp "$work/unpacked/$f" "$old/unpacked/$f"; done
mkdir "$work/stage1" "$work/stage2"
(cd "$work/stage1"; gzip -dc "$work/unpacked/ramdisk" |
    cpio --quiet -idm --no-absolute-filenames 'payload/*' init bin/tb371fc-reboot)
(cd "$work/stage1/payload"; sha256sum -c SHA256SUMS)
for f in Image board.dtb cmdline; do cmp "$work/stage1/payload/$f" "$stage/$f"; done
cmp "$work/stage1/init" "$old/stage1/init"
cmp "$work/stage1/bin/tb371fc-reboot" "$old/stage1/bin/tb371fc-reboot"
(cd "$work/stage2"; gzip -dc "$work/stage1/payload/initramfs.cpio.gz" |
    cpio --quiet -idm --no-absolute-filenames init bin/tb371fc-probe-ro-ufs bin/tb371fc-ro-loop)
cmp "$work/stage2/init" "$work/inputs/init"
cmp "$work/stage2/bin/tb371fc-probe-ro-ufs" "$repo/tools/ack-workflow/probe-ro-ufs.sh"
cmp "$work/stage2/bin/tb371fc-ro-loop" "$work/ro-loop"
test "$(fdtget -tx "$work/stage1/payload/board.dtb" /soc@0/pinctrl@f100000 gpio-reserved-ranges)" = '1c 4'
test "$(stat -c %s "$work/tb371fc-android16-firststage.img")" -le 104857600
cp "$work/tb371fc-android16-firststage.img" "$work/payload/SHA256SUMS" "$work/inputs/init" "$host/"
(cd "$host"; sha256sum tb371fc-android16-firststage.img | tee recovery.sha256)

