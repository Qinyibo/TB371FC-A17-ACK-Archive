#!/bin/bash
set -euo pipefail
dst=/mnt/d/capture/test-202-ufs-erofs-correct-cnss
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
old=/mnt/d/capture/test-201-ufs-erofs-boot-a-probe
dtbo=/mnt/d/capture/test-195-normal-boot-dtbo-readback/dtbo-a-original.img
tools=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
work=$(mktemp -d /var/tmp/tb371fc-202-cnss.XXXXXX)
cd "$work"
(cd "$old"; sha256sum -c SHA256SUMS)
printf '%s  %s\n' d82c51b5b85c8a9c7d8a163d4fc24e61f7abbd93f5728a7235dcfb809e3b8b17 "$dtbo" | sha256sum -c -
python3 -B "$tools/unpack_bootimg.py" --boot_img "$old/test-201.img" --out seed > seed.header
python3 -B "$repo/scripts/set-tb371fc-r108-cnss-dtb.py" seed/dtb stage1-board.dtb
python3 -B - "$dtbo" <<'PY'
from pathlib import Path
import struct, sys
table = Path(sys.argv[1]).read_bytes()
magic, total, _, esize, count, offset, _, version = struct.unpack_from(">8I", table)
assert magic == 0xd7b7ab1e and count == 14 and esize == 32 and version == 0
length, pos = struct.unpack_from(">2I", table, offset + 2 * esize)
assert offset + count * esize <= pos < pos + length <= total
Path("entry2.dtbo").write_bytes(table[pos:pos + length])
for kind, path in (("off", "stage1-board.dtb"), ("stock", "seed/dtb")):
    bundle = Path(path).read_bytes()
    for i in range(3):
        magic, length = struct.unpack_from(">II", bundle)
        assert magic == 0xd00dfeed and 40 <= length <= len(bundle)
        Path(f"{kind}-{i}.dtb").write_bytes(bundle[:length])
        bundle = bundle[length:]
    Path(f"{kind}-tail.bin").write_bytes(bundle)
PY
cmp off-tail.bin stock-tail.bin
node=/soc/qcom,cnss-qca6390@b0000000
for i in 0 1 2; do
    test "$(fdtget -ts "off-$i.dtb" "$node" status)" = disabled
    fdtput -ts "stock-$i.dtb" "$node" status disabled
    cmp "stock-$i.dtb" "off-$i.dtb"
done
fdtoverlay -i off-0.dtb -o after-overlay.dtb entry2.dtbo
test "$(fdtget -ts after-overlay.dtb "$node" status)" = disabled
echo 'Original overlay idx=2 leaves CNSS disabled on base idx=0'
cmdline=$(sed -n 's/^command line args: //p' seed.header)
test -z "$(sed -n 's/^additional command line args: //p' seed.header)"
python3 -B "$tools/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 11.0.0 --os_patch_level 2024-02 \
    --kernel seed/kernel --dtb stage1-board.dtb --ramdisk seed/ramdisk \
    --cmdline "$cmdline" --output test-202.img
python3 -B "$tools/unpack_bootimg.py" --boot_img test-202.img --out readback > "$dst/unpack.log"
cmp seed/kernel readback/kernel
cmp seed/ramdisk readback/ramdisk
cmp stage1-board.dtb readback/dtb
test "$(sed -n 's/^command line args: //p' "$dst/unpack.log")" = "$cmdline"
test "$(stat -c %s test-202.img)" -le 100663296
install -m0644 test-202.img "$dst/test-202.img"
(cd "$dst"; sha256sum test-202.img > SHA256SUMS)
python3 -B "$repo/scripts/inspect-boot-v2.py" "$dst/test-202.img" > "$dst/inspect.json"
