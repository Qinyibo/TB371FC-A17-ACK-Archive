import struct
import sys
from pathlib import Path

src = Path(sys.argv[1]).read_bytes()
folder = Path(sys.argv[2])
magic, total, header, entry, count, offset, page, version = struct.unpack_from(">8I", src)
assert magic == 0xd7b7ab1e and total == len(src) and header == entry == 32 and offset == 32
print(f"Image magic {magic:x} size {total} count {count} page {page} version {version}")
for i in range(count):
    size, start, ident, rev, *extra = struct.unpack_from(">8I", src, offset+i*entry)
    assert offset+count*entry <= start and start+size <= total
    body = src[start:start+size]
    assert body[:4] == bytes.fromhex("d00dfeed")
    print(i, size, start, hex(ident), rev, extra)
    if i == 2:
        (folder / "original-entry2.dtbo").write_bytes(body)
