from bisect import bisect_right
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

root = Path(sys.argv[1])
parts_dir = root / "super-parts-32m"
parts = json.loads((parts_dir / "manifest.json").read_text(encoding="utf-8-sig"))
partition_list = json.loads((root / "manifest.json").read_text(encoding="utf-8-sig"))["logical_partitions"]
partition = next(entry for entry in partition_list if entry["name"] == "vendor_a")
parts, expanded = parts["parts"], parts["expanded_size"]
offsets = [p["start"] for p in parts]

def raw_span(f, part):
    magic, major, minor, hsz, csz, bs, blocks, count, crc = struct.unpack("<I4H4I", f.read(28))
    if (magic, major, minor, hsz, csz, bs, blocks * bs) != (0xed26ff3a, 1, 0, 28, 12, 4096, expanded):
        raise ValueError(f"Unsupported sparse format: {part['file']}")
    cursor, raw = 0, None
    for _ in range(count):
        kind, _, length, total = struct.unpack("<HHII", f.read(12))
        size = length * bs
        if kind == 0xcac1 and raw is None and total == csz + size:
            if (cursor, size) != (part["start"], part["raw_bytes"]):
                raise ValueError(f"Raw range mismatch: {part['file']}")
            raw = f.tell()
            f.seek(size, 1)
        elif not (kind == 0xcac3 and total == csz):
            raise ValueError(f"Unexpected sparse chunk: {part['file']}")
        cursor += size
    if cursor != expanded or raw is None or f.tell() != part["size"]:
        raise ValueError(f"Truncated or incorrect sparse part: {part['file']}")
    return raw

def read_range(start, size):
    while size:
        part = parts[bisect_right(offsets, start) - 1]
        relative = start - part["start"]
        remaining = min(size, part["raw_bytes"] - relative)
        if remaining <= 0:
            raise ValueError("Uncovered byte range")
        with (parts_dir / part["file"]).open("rb") as source:
            raw = raw_span(source, part)
            source.seek(raw + relative)
            while remaining:
                data = source.read(min(remaining, 1 << 20))
                if not data:
                    raise EOFError(part["file"])
                yield data
                remaining -= len(data)
                start += len(data)
                size -= len(data)

def vendor_extents(prefix):
    offset = 12288
    magic, major, minor, length = struct.unpack_from("<IHHI", prefix, offset)
    if (magic, major, minor, length) != (0x414C5030, 10, 2, 256):
        raise ValueError("Unexpected logical partition metadata")
    header = bytearray(prefix[offset:offset + length])
    claimed = bytes(header[12:44])
    header[12:44] = bytes(32)
    table_size, = struct.unpack_from("<I", header, 44)
    tables = prefix[offset + length:offset + length + table_size]
    if sha256(header).digest() != claimed or sha256(tables).digest() != header[48:80]:
        raise ValueError("Unverified metadata")
    poff, pcount, psize = struct.unpack_from("<III", header, 80)
    eoff, ecount, esize = struct.unpack_from("<III", header, 92)
    if (psize, esize) != (52, 24):
        raise ValueError("Unexpected partition table entry size")
    for index in range(pcount):
        name, attrs, first, count, group = struct.unpack_from("<36sIIII", tables, poff + index * psize)
        if name.rstrip(b"\0") == b"vendor_a":
            break
    else:
        raise ValueError("vendor_a missing")
    if count < 1 or first + count > ecount:
        raise ValueError("Invalid extent count")
    extents = []
    for index in range(first, first + count):
        sectors, kind, sector, disk = struct.unpack_from("<QIQI", tables, eoff + index * esize)
        start, size = sector * 512, sectors * 512
        if kind != 0 or disk != 0 or not size or start + size > expanded:
            raise ValueError("Expected nonempty linear extent inside super")
        extents.append((start, size))
    return extents

source_prefix = b"".join(read_range(0, 2 << 20))
extents = vendor_extents(source_prefix)
print("Archive vendor_a extents:", extents, flush=True)
digest = sha256()
for start, size in extents:
    for block in read_range(start, size):
        digest.update(block)
size = sum(length for _, length in extents)
if (size, digest.hexdigest()) != (partition["bytes"], partition["sha256"]):
    raise SystemExit(f"Archive vendor_a does not match manifest: {size} {digest.hexdigest()}")
live = vendor_extents(Path(sys.argv[2]).read_bytes())
print(f"Archive vendor_a {size} bytes sha256={digest.hexdigest()}", flush=True)
print(f"173 live vendor_a metadata extents match={extents == live} {live}", flush=True)

