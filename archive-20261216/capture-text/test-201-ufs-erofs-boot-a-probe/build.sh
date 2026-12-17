#!/bin/bash
set -euo pipefail
dst=/mnt/d/capture/test-201-ufs-erofs-boot-a-probe
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
stock=/mnt/d/TB371FC-release/.patch_cache_v142/boot_a-kb53-ksu33055.img
paths=/mnt/d/capture/test-186-ufs-recovery-audit
old=/mnt/d/capture/test-180-ack-ufs-readonly
diag=/mnt/d/capture/test-190-ack-direct-ufs-probe
tools=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
gen=/var/tmp/ack-61865-build/out/usr/gen_init_cpio
work=$(mktemp -d /var/tmp/tb371fc-201-ufs-erofs.XXXXXX)
cd "$work"
printf '%s  %s\n' 6f77311bff0f41c2e07e0d377c55c9601f8f3c805813dc2f755a1f2a106d089e "$stock" | sha256sum -c -
(cd "$old"; sha256sum -c recovery.sha256)
(cd "$diag"; sha256sum -c SHA256SUMS)
(cd "$paths"; sha256sum -c SHA256SUMS)
python3 -B "$tools/unpack_bootimg.py" --boot_img "$stock" --out stock > stock.header
python3 -B "$tools/unpack_bootimg.py" --boot_img "$old/tb371fc-android16-firststage.img" --out stage1 > stage1.header
python3 -B "$tools/unpack_bootimg.py" --boot_img "$diag/test-190.img" --out stage2 > stage2.header
mkdir extracted
(cd extracted; gzip -dc ../stage1/ramdisk | cpio --quiet -idm --no-absolute-filenames payload/SHA256SUMS payload/cmdline)
python3 -B - "$repo/tools/ack-workflow/probe-ro-ufs.sh" "$paths" <<'PY'
from pathlib import Path
from hashlib import sha256
import sys
probe = Path(sys.argv[1]).read_text()
images = Path(sys.argv[2])
start = '    "$bb" mount -t "$fs" -o "$options" "$loop" "$mount_path"'
assert probe.count(start) == 1
case = ['    case "$partition" in']
for name in ("system", "vendor"):
    with (images / f"{name}.img").open("rb") as source:
        prefix = source.read(4096)
    assert len(prefix) == 4096 and prefix[1024:1028] == bytes.fromhex('e2e1f5e0')
    digest = sha256(prefix).hexdigest()
    case.append(f"        {name}_a) expected={digest} ;;")
case.extend(('        *) expected= ;;', '    esac',
             '    if [ -n "$expected" ]; then',
             '        [ "$fs" = erofs ] || fail "$partition is $fs instead of erofs"',
             '        prefix=$("$bb" dd if="$loop" bs=4096 count=1 2>/dev/null | "$bb" sha256sum)',
             '        [ "${prefix%% *}" = "$expected" ] || fail "$partition image prefix mismatch"',
             '        report "installed $partition EROFS prefix verified"',
             '    fi'))
Path("probe.sh").write_text(probe.replace(start, "\n".join(case) + "\n" + start))
PY
sh -n probe.sh
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" stage2/ramdisk "$gen" stage2.cpio.gz \
    --replace bin/tb371fc-probe-ro-ufs=probe.sh
(
 cd extracted/payload
 sha256sum ../../stage2/kernel ../../stage2/dtb ../../stage2.cpio.gz cmdline |
    sed 's#  ../../stage2/kernel$#  Image#;s#  ../../stage2/dtb$#  board.dtb#;s#  ../../stage2.cpio.gz$#  initramfs.cpio.gz#' > SHA256SUMS
)
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" stage1/ramdisk "$gen" stage1.cpio.gz \
    --replace payload/Image=stage2/kernel --replace payload/board.dtb=stage2/dtb \
    --replace payload/initramfs.cpio.gz=stage2.cpio.gz \
    --replace payload/SHA256SUMS=extracted/payload/SHA256SUMS
cmdline=$(sed -n 's/^command line args: //p' stage1.header)
extra=$(sed -n 's/^additional command line args: //p' stage1.header)
test -z "$extra"
test "${#cmdline}" -lt 512
grep -qw 'watchdog_v2.enable=0' <<< "$cmdline"
python3 -B "$tools/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 11.0.0 --os_patch_level 2024-02 \
    --kernel stage1/kernel --dtb stock/dtb --ramdisk stage1.cpio.gz \
    --cmdline "$cmdline" --output test-201.img
python3 -B "$tools/unpack_bootimg.py" --boot_img test-201.img --out readback > "$dst/unpack.log"
cmp readback/kernel stage1/kernel
cmp readback/dtb stock/dtb
mkdir final-stage1 final-stage2
(cd final-stage1; gzip -dc ../readback/ramdisk | cpio --quiet -idm --no-absolute-filenames 'payload/*')
(cd final-stage1/payload; sha256sum -c SHA256SUMS)
cmp final-stage1/payload/initramfs.cpio.gz stage2.cpio.gz
(cd final-stage2; gzip -dc ../final-stage1/payload/initramfs.cpio.gz | cpio --quiet -idm --no-absolute-filenames bin/tb371fc-probe-ro-ufs)
cmp final-stage2/bin/tb371fc-probe-ro-ufs probe.sh
test "$(stat -c %s test-201.img)" -le 100663296
install -m0644 test-201.img "$dst/test-201.img"
install -m0644 probe.sh "$dst/probe.sh"
(cd "$dst"; sha256sum test-201.img > SHA256SUMS)
python3 -B "$repo/scripts/inspect-boot-v2.py" "$dst/test-201.img" > "$dst/inspect.json"
