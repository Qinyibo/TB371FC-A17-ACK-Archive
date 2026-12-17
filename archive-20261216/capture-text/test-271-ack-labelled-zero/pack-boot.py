"""Replace the 260-0 FDT with the minimal labelled ACK base."""

import hashlib
from pathlib import Path
import struct


def align(size):
    return (size + 4095) & ~4095


def legacy_id(kernel, ramdisk, dtb):
    digest = hashlib.sha1(usedforsecurity=False)
    for payload in (kernel, ramdisk, b"", b"", dtb):
        digest.update(payload)
        digest.update(struct.pack("<I", len(payload)))
    return digest.digest().ljust(32, b"\0")


out = Path(__file__).resolve().parent
source = out.parent / "test-260-ack-dtb-only"
image = (source / "test-260-ack-dtb-0.img").read_bytes()
before = (source / "ack-0.dtb").read_bytes()
after = (out.parent / "test-270-ack-labelled-overlay" / "ack-labelled.dtb").read_bytes()
assert hashlib.sha256(image).hexdigest() == "cc47d2318ca42e0c09abb04c3c7202cd87f8a705d9c579737d55d2c0e50e09bc"
assert hashlib.sha256(after).hexdigest() == "a3f73e1d9ece2aa36365d59be9b580524080e2eae16bbc85a8cdf1ab72be21d0"
assert len(image) == 100663296 and image[:8] == b"ANDROID!"
assert struct.unpack_from("<II", image, 36) == (4096, 2)
assert struct.unpack_from("<IQI", image, 1632) == (0, 0, 1660)
assert struct.unpack_from("<I", image, 24)[0] == 0
kernel_size, ramdisk_size, dtb_size = (struct.unpack_from("<I", image, field)[0] for field in (8, 16, 1648))
ramdisk_start = 4096 + align(kernel_size)
dtb_start = ramdisk_start + align(ramdisk_size)
kernel = image[4096:4096 + kernel_size]
ramdisk = image[ramdisk_start:ramdisk_start + ramdisk_size]
assert dtb_size == len(before) and image[dtb_start:dtb_start + dtb_size] == before
assert image[576:608] == legacy_id(kernel, ramdisk, before)
assert len(after) > dtb_size and not any(image[dtb_start + dtb_size:])
header = bytearray(image[:4096])
struct.pack_into("<I", header, 1648, len(after))
header[576:608] = legacy_id(kernel, ramdisk, after)
result = (bytes(header) + image[4096:dtb_start] + after).ljust(len(image), b"\0")
assert len(result) == len(image) and result[4096:dtb_start] == image[4096:dtb_start]
path = out / "test-271-ack-labelled-0.img"
with path.open("xb") as stream:
    stream.write(result)
digest = hashlib.sha256(result).hexdigest()
with path.open("rb") as stream:
    assert hashlib.file_digest(stream, "sha256").hexdigest() == digest
(out / "SHA256SUMS").write_text(f"{digest}  {path.name}\n", encoding="ascii")
print(f"{digest}  {path.name}")
