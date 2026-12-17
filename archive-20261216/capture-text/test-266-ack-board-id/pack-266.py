"""Repack the two verified 260 images with a one-byte board-id change."""

import hashlib
from pathlib import Path
import struct


out = Path(__file__).resolve().parent
base = out.parent / "test-260-ack-dtb-only"
original = (base / "ack-0.dtb").read_bytes()
candidate = (out / "ack-board-b.dtb").read_bytes()
assert hashlib.sha256(original).hexdigest() == "90cc9c19e0a405d4e76e716c87f4b6f9f9fee35b50825fef3c8fe73a8d0b1540"
assert len(original) == len(candidate)
changed = [offset for offset, (old, new) in enumerate(zip(original, candidate)) if old != new]
assert len(changed) == 1
offset = changed[0]
assert original[offset] == 0 and candidate[offset] == 0xB
print(f"DTB byte offset {offset:#x}: 00 -> 0b")


def align(size):
    return (size + 4095) & ~4095


def legacy_id(kernel, ramdisk, dtb):
    digest = hashlib.sha1(usedforsecurity=False)
    for payload in (kernel, ramdisk, b"", b"", dtb):
        digest.update(payload)
        digest.update(struct.pack("<I", len(payload)))
    return digest.digest().ljust(32, b"\0")


rows = []
checksums = {name: digest for digest, name in (line.split() for line in (base / "SHA256SUMS").read_text().splitlines())}
for seconds in (0, 4):
    name = f"test-260-ack-dtb-{seconds}.img"
    image = (base / name).read_bytes()
    assert hashlib.sha256(image).hexdigest() == checksums[name]
    assert len(image) == 100663296 and image[:8] == b"ANDROID!"
    assert struct.unpack_from("<II", image, 36) == (4096, 2)
    assert struct.unpack_from("<IQI", image, 1632) == (0, 0, 1660)
    assert struct.unpack_from("<I", image, 24)[0] == 0
    kernel_size, ramdisk_size, dtb_size = (struct.unpack_from("<I", image, field)[0] for field in (8, 16, 1648))
    ramdisk_start = 4096 + align(kernel_size)
    dtb_start = ramdisk_start + align(ramdisk_size)
    kernel = image[4096:4096 + kernel_size]
    ramdisk = image[ramdisk_start:ramdisk_start + ramdisk_size]
    assert dtb_size == len(original) and image[dtb_start:dtb_start + dtb_size] == original
    assert image[576:608] == legacy_id(kernel, ramdisk, original)
    result = bytearray(image)
    result[576:608] = legacy_id(kernel, ramdisk, candidate)
    result[dtb_start + offset] = candidate[offset]
    assert result[608:dtb_start] == image[608:dtb_start]
    assert result[dtb_start:dtb_start + dtb_size] == candidate and len(result) == len(image)
    path = out / f"test-266-ack-board-b-{seconds}.img"
    with path.open("xb") as stream:
        stream.write(result)
    digest = hashlib.sha256(result).hexdigest()
    assert hashlib.file_digest(path.open("rb"), "sha256").hexdigest() == digest
    rows.append(f"{digest}  {path.name}")

(out / "SHA256SUMS").write_text("\n".join(rows) + "\n", encoding="ascii")
print("\n".join(rows))
