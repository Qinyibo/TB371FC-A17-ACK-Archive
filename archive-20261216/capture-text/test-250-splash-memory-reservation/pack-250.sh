#!/usr/bin/env bash
set -euo pipefail
capture=/mnt/d/capture/test-250-splash-memory-reservation
base=/mnt/d/capture/test-247-direct-keys-probe/test-247.img
mk=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
work=$(mktemp -d /var/tmp/tb371fc-250-splash-reserve.XXXXXX)
printf 'ext4 staging: %s\n' "$work"
cd "$work"
printf '%s  %s\n' d448f2578fb279bc4528e4356943eb3f2b105a0970cfbfb457be063569b36341 "$base" | sha256sum -c
python3 -B "$mk/unpack_bootimg.py" --boot_img "$base" --out old > before.header
python3 -B - old/dtb /mnt/d/capture/test-247-direct-keys-probe/runtime.dtb <<'PY'
import struct, subprocess, sys

dtb = sys.argv[1]
start = 0x9c000000
size = 0x2300000
end = start + size
def get(*args):
    return subprocess.check_output(["fdtget", *args], text=True).split()

def address(hi, lo):
    return (int(hi, 16) << 32) | int(lo, 16)

def entries(node):
    if "reg" not in get("-p", dtb, node):
        return []
    cells = get("-tx", dtb, node, "reg")
    if len(cells) % 4:
        raise RuntimeError(f"Unexpected address or size encoding: {node}")
    return [(address(*cells[i:i+2]), address(*cells[i+2:i+4])) for i in range(0, len(cells), 4)]

for node in get("-l", dtb, "/reserved-memory"):
    for base, length in entries(f"/reserved-memory/{node}"):
        assert not (base < end and start < base + length), (node, hex(base), hex(length))

with open(dtb, "rb") as f:
    header = f.read(40)
    assert header[:4] == b"\xd0\x0d\xfe\xed"
    f.seek(struct.unpack_from(">I", header, 16)[0])
    while True:
        base, length = struct.unpack(">QQ", f.read(16))
        if not base and not length:
            break
        assert not (base < end and start < base + length), (hex(base), hex(length))

dtb = sys.argv[2]
cells = get("-tx", dtb, "/memory@80000000", "reg")
assert any(address(*cells[i:i+2]) <= start and end <= address(*cells[i:i+2]) + address(*cells[i+2:i+4]) for i in range(0, len(cells), 4)), cells
print(f"Input reservation map has no overlap; actual 247 runtime /memory includes {start:#x}..{end - 1:#x}.")
PY
dtc -q -I dtb -O dts old/dtb -o base.dts
cat base.dts "$capture/tb371fc-boot-splash-reservation.dtsi" > splash.dts
dtc -q -I dts -O dtb splash.dts -o board.dtb
test "$(fdtget -tx board.dtb /reserved-memory/boot-splash@9c000000 reg)" = "0 9c000000 0 2300000"
fdtget -p board.dtb /reserved-memory/boot-splash@9c000000 | grep -Fx no-map
for path in old/dtb board.dtb; do
    dtc -q -s -I dtb -O dts "$path" -o "${path##*/}.sorted.dts"
done
diff -u dtb.sorted.dts board.dtb.sorted.dts > reservation.diff || test "$?" = 1
test "$(grep -E '^\+' reservation.diff | grep -vE '^\+\+\+' | wc -l)" -eq 5
test "$(grep -E '^-' reservation.diff | grep -vE '^---' | wc -l)" -eq 0
cmdline=$(sed -n 's/^command line args: //p' before.header)
python3 -B "$mk/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel old/kernel --dtb board.dtb --ramdisk old/ramdisk --cmdline "$cmdline" --output test-250-recovery.img
python3 -B "$mk/unpack_bootimg.py" --boot_img test-250-recovery.img --out new > after.header
diff -u <(sed '/^dtb size:/d' before.header) <(sed '/^dtb size:/d' after.header)
cmp old/kernel new/kernel
cmp old/ramdisk new/ramdisk
cmp board.dtb new/dtb
test "$(stat -c %s test-250-recovery.img)" -le 100663296
cp test-250-recovery.img test-250-normal.img
truncate -s 100663296 test-250-normal.img
cmp -n "$(stat -c %s test-250-recovery.img)" test-250-recovery.img test-250-normal.img
install -m0644 test-250-recovery.img test-250-normal.img board.dtb reservation.diff after.header "$capture/"
(cd "$capture"; sha256sum test-250-recovery.img test-250-normal.img board.dtb > SHA256SUMS; sha256sum -c SHA256SUMS; cat SHA256SUMS)
