#!/bin/bash
set -euo pipefail
here=/mnt/d/capture/test-195-normal-boot-dtbo-readback
baseline=/var/tmp/tb371fc-ack-direct-ufs-probe.ysxgut/unpacked/dtb
native=/mnt/d/capture/test-185-ack-ufs-data-preflight/first-stage/board.dtb
scratch=$(mktemp -d /var/tmp/tb371fc-195-dtbo-a.XXXXXX)
cd "$scratch"
python3 -B - "$here/dtbo-a-original.img" <<'PY'
from pathlib import Path
import struct, sys
blob = Path(sys.argv[1]).read_bytes()
magic, total, hdr, entry_len, count, offset, page, version = struct.unpack_from(">8I", blob)
assert magic == 0xd7b7ab1e and total <= len(blob) and hdr >= 32 and entry_len >= 32
assert offset >= hdr and offset + count * entry_len <= total
print(f"magic={magic:#x} total={total} header={hdr} entry_size={entry_len} count={count} entries_offset={offset} page={page} version={version}")
for i in range(count):
    n, at, *ids = struct.unpack_from(">8I", blob, offset + i * entry_len)
    assert offset + count * entry_len <= at <= at + n <= total
    data = blob[at:at+n]
    assert data[:4] == b"\xd0\x0d\xfe\xed"
    Path(f"stock-{i}.dtbo").write_bytes(data)
    print(f"{i} offset={at} size={n} ids={ids}")
PY
for input in stock-*.dtbo; do
    printf '%s model=' "$input"; fdtget -t s "$input" / model || :
    printf '%s board-id=' "$input"; fdtget -t x "$input" / qcom,board-id || :
    if fdtoverlay -i "$baseline" -o result.dtb "$input"; then echo "190 overlay PASS $input"; else echo "190 overlay FAIL $input"; fi
    if fdtoverlay -i "$native" -o result.dtb "$input"; then echo "192 overlay PASS $input"; else echo "192 overlay FAIL $input"; fi
done
echo "scratch=$scratch"
