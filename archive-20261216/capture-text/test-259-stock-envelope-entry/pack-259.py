import gzip
import hashlib
from pathlib import Path
import struct

root = Path("D:/capture")
out = root / "test-259-stock-envelope-entry"

def boot_v2(path, expected):
    image = path.read_bytes()
    assert len(image) == 100663296 and hashlib.sha256(image).hexdigest() == expected
    h = image[:4096]
    assert h[:8] == b"ANDROID!"
    assert struct.unpack_from("<I", h, 24)[0] == 0  # No second payload.
    assert struct.unpack_from("<II", h, 36) == (4096, 2)
    assert struct.unpack_from("<IQI", h, 1632) == (0, 0, 1660)
    sizes = tuple(struct.unpack_from("<I", h, p)[0] for p in (8, 16, 1648))
    parts = []
    at = 4096
    for size in sizes:
        parts.append(image[at:at + size])
        at += (size + 4095) // 4096 * 4096
    assert not any(image[at:]) and h[576:608] == legacy_id(*parts)
    return h, *parts

def legacy_id(kernel, ramdisk, dtb):
    acc = hashlib.sha1(usedforsecurity=False)
    for data in (kernel, ramdisk, b"", b"", dtb):
        acc.update(data)
        acc.update(struct.pack("<I", len(data)))
    return acc.digest().ljust(32, b"\0")

def pad(data):
    return data.ljust((len(data) + 4095) // 4096 * 4096, b"\0")

control = root / "test-246-stock-kernel-gzip-control" / "test-246.img"
base_header, _, stock_ramdisk, stock_dtb = boot_v2(
    control, "7aaa43cb972aa85509ff53ad46f38bb9c569b6d3cad87b4921cca24604af271a"
)
expected_240 = {
    0: "792384481a17a222c09e1ec89b04bc80cc839df9bfc43749eb6937ae8ea6e2cf",
    4: "2eac1260278ef85ce7c37822b5ad45c21ad48ab939cec448706647fa43c11ee7",
}
kernels = {}
for seconds, expected in expected_240.items():
    donor = root / "test-240-ack-entry-time-marker" / f"test-240-normal-{seconds}.img"
    _, kernel, _, _ = boot_v2(donor, expected)
    kernels[seconds] = kernel

before, after = (gzip.decompress(kernels[n]) for n in (0, 4))
marker = 0x25520C0
assert len(before) == len(after) == 49399816
assert before[56:60] == after[56:60] == b"ARMd"
assert before[:marker] == after[:marker] and before[marker + 1:] == after[marker + 1:]
assert (before[marker], after[marker]) == (0x0C, 0x8C)

rows = []
for seconds, kernel in kernels.items():
    header = bytearray(base_header)
    struct.pack_into("<I", header, 8, len(kernel))
    header[576:608] = legacy_id(kernel, stock_ramdisk, stock_dtb)
    image = bytes(header) + pad(kernel) + pad(stock_ramdisk) + pad(stock_dtb)
    assert len(image) <= 100663296
    image = image.ljust(100663296, b"\0")
    path = out / f"test-259-stock-envelope-{seconds}.img"
    with path.open("xb") as f:
        f.write(image)
    digest = hashlib.sha256(image).hexdigest()
    new_header, new_kernel, new_ramdisk, new_dtb = boot_v2(path, digest)
    assert new_kernel == kernel and new_ramdisk == stock_ramdisk and new_dtb == stock_dtb
    assert new_header[:8] == base_header[:8]
    assert new_header[12:576] == base_header[12:576] and new_header[608:] == base_header[608:]
    rows.append(f"{digest}  {path.name}")
(out / "SHA256SUMS").write_text("\n".join(rows) + "\n", encoding="ascii")
print("\n".join(rows))