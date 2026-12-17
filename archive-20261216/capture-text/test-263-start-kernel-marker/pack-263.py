"""Pack the 263 post-MMU timing controls with read-back checks."""
from pathlib import Path
import gzip
import hashlib
import struct

capture = Path("D:/capture")
out = capture / "test-263-start-kernel-marker"
calibration = capture / "test-240-ack-entry-time-marker"
normal = capture / "test-261-stock-first-only"
page = 4096

def digest(data):
    return hashlib.sha256(data).hexdigest()

def aligned(n):
    return (n + page - 1) // page * page

def legacy_id(kernel, ramdisk, dtb):
    acc = hashlib.sha1(usedforsecurity=False)
    for part in (kernel, ramdisk, b"", b"", dtb):
        acc.update(part)
        acc.update(struct.pack("<I", len(part)))
    return acc.digest().ljust(32, b"\0")

def split(image):
    h = image[:page]
    assert h[:8] == b"ANDROID!" and struct.unpack_from("<II", h, 36) == (page, 2)
    assert struct.unpack_from("<I", h, 24) == (0,)
    assert struct.unpack_from("<IQI", h, 1632) == (0, 0, 1660)
    parts = []
    offset = page
    for position in (8, 16, 1648):
        (size,) = struct.unpack_from("<I", h, position)
        parts.append(image[offset:offset+size])
        offset += aligned(size)
    assert offset <= len(image) and not any(image[offset:])
    assert h[576:608] == legacy_id(*parts)
    return h, *parts

def verified(path, sha):
    blob = path.read_bytes()
    assert digest(blob) == sha, path
    return blob

a, b = (out / f"seconds-{n}" / "Image" for n in (0, 4))
images = {0: a.read_bytes(), 4: b.read_bytes()}
assert len(images[0]) == len(images[4]) == 49399816
assert all(image[56:60] == b"ARMd" for image in images.values())
# Keep the zero build's link metadata. Transfer precisely the instruction
# emitted for the four-second variant, as verified by the matching symbol maps.
point = 0x2569744
different = {i for i, (x, y) in enumerate(zip(images[0], images[4])) if x != y}
notes = set(range(0x2542540, 0x2542554))
timestamps = {0x1d7da20, 0x1d7da21, 0x2ea0b73, 0x2ea0b74}
assert different == {point} | notes | timestamps
assert images[0][0x254253c:0x2542540] == images[4][0x254253c:0x2542540] == b"GNU\0"
assert struct.unpack_from("<I", images[0], point) == (0x5280000c,)
assert struct.unpack_from("<I", images[4], point) == (0x5280008c,)
images[4] = images[0][:point] + images[4][point:point + 4] + images[0][point + 4:]
assert images[4][:point] == images[0][:point] and images[4][point+1:] == images[0][point+1:]
def symbol(file, name):
    return next(int(line.split()[0],16) for line in file.read_text().splitlines()
                if line.split()[-1] == name)

symbols = a.parent / "System.map"
assert symbols.read_bytes() == (b.parent / "System.map").read_bytes()
assert (a.parent / ".config").read_bytes() == (b.parent / ".config").read_bytes()
off = symbol(symbols, "__primary_switched") - symbol(symbols, "_text")
assert off <= point < off + 512
ref_policy = calibration / "seconds-0" / "Module.symvers"
assert (a.parent / "Module.symvers").read_bytes() == (b.parent / "Module.symvers").read_bytes() == ref_policy.read_bytes()
print(f"Verified start_kernel marker at Image+{point:#x} inside __primary_switched (Image+{off:#x}); module CRC manifest unchanged.")

inputs = {
    "normal": (normal / "test-261-stock-first-4.img", "c2e2b3c559954313e9ed1b9eace119d1dab4506fc103dcac7ce8e6d9424e9b06"),
    "recovery": (calibration / "test-240-recovery-0.img", "ad6fce97b829ee19fe8c69a3343830a6be4a09d066aa86b826d9b1e33c6ba7ce"),
}
rows = []
for route, (src, sha) in inputs.items():
    template = verified(src, sha)
    header, original_kernel, ramdisk, dtb = split(template)
    for marker, image in images.items():
        kernel = gzip.compress(image, compresslevel=6, mtime=0) if route == "normal" else image
        assert (gzip.decompress(kernel) if route == "normal" else kernel) == image
        new_header = bytearray(header)
        struct.pack_into("<I", new_header, 8, len(kernel))
        new_header[576:608] = legacy_id(kernel, ramdisk, dtb)
        packed = bytes(new_header) + b"".join(
            part.ljust(aligned(len(part)), b"\0") for part in (kernel, ramdisk, dtb)
        )
        if route == "normal":
            assert len(packed) <= 100663296
            packed = packed.ljust(100663296, b"\0")
        assert len(packed) <= 104857600
        path = out / f"test-263-{route}-{marker}.img"
        with path.open("xb") as stream:
            stream.write(packed)
        actual = path.read_bytes()
        h, k, r, d = split(actual)
        assert (k, r, d) == (kernel, ramdisk, dtb)
        assert h[:8] == header[:8] and h[12:576] == header[12:576] and h[608:] == header[608:]
        rows.append(f"{digest(actual)}  {path.name}")
(out / "SHA256SUMS").write_text("\n".join(rows) + "\n", encoding="ascii")
print("\n".join(rows))