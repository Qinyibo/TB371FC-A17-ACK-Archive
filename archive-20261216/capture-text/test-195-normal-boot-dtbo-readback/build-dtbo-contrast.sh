#!/bin/bash
set -euo pipefail
old=/mnt/d/capture/test-189-ack-recovery-dtbo
dir=/mnt/d/capture/test-195-normal-boot-dtbo-readback
baseline=/var/tmp/tb371fc-ack-direct-ufs-probe.ysxgut/unpacked/dtb
native=/mnt/d/capture/test-185-ack-ufs-data-preflight/first-stage/board.dtb
work=$(mktemp -d /var/tmp/tb371fc-195-neutral-dtbo.XXXXXX)
cd "$work"
head -c 4299963 "$dir/dtbo-a-original.img" > table.dtbo
if cmp table.dtbo /var/tmp/tb371fc-183-fdt-compare.gYXLHF/original/recovery_dtbo; then
    echo 'Stock dtbo_a table equals the table embedded in original recovery_a'
fi
python3 -B "$old/build-empty-dtbo.py" table.dtbo safe.dtbo
for input in safe-*.dtbo; do
    for base in "$baseline" "$native"; do
        fdtoverlay -i "$base" -o merged.dtb "$input"
        dtc -q -I dtb -O dts -s "$base" -o expected.dts
        dtc -q -I dtb -O dts -s merged.dtb -o actual.dts
        cmp expected.dts actual.dts
    done
done
test -s safe.dtbo
install -m0644 safe.dtbo "$dir/dtbo-a-neutral.dtbo"
python3 -B - "$dir/dtbo-a-original.img" "$dir/dtbo-a-neutral.dtbo" "$dir/dtbo-a-neutral.img" <<'PY'
import hashlib
import sys
from pathlib import Path
original, table, output = map(Path, sys.argv[1:])
image = original.read_bytes()
head = table.read_bytes()
assert len(image) == 25165824 and 4096 < len(head) < 4299963
assert hashlib.sha256(image).hexdigest() == "d82c51b5b85c8a9c7d8a163d4fc24e61f7abbd93f5728a7235dcfb809e3b8b17"
payload = head + image[len(head):]
assert len(payload) == len(image)
with output.open("xb") as stream:
    stream.write(payload)
print(f"24 MiB full partition image; original bytes kept beyond neutral table at offset {len(head)}")
print(f"sha256={hashlib.sha256(payload).hexdigest()}")
PY
(cd "$dir"; sha256sum dtbo-a-neutral.img dtbo-a-neutral.dtbo > SHA256SUMS)
