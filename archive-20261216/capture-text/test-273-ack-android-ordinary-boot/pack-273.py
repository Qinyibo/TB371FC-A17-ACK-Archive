"""Pack the verified 258 Android payload for ordinary 270-style boot v2."""

import hashlib
from pathlib import Path
import struct


def align(size):
    return (size + 4095) & ~4095


def digest(data):
    return hashlib.sha256(data).hexdigest()


def image_id(kernel, ramdisk, dtb):
    state = hashlib.sha1(usedforsecurity=False)
    for part in (kernel, ramdisk, b"", b"", dtb):
        state.update(part)
        state.update(struct.pack("<I", len(part)))
    return state.digest().ljust(32, b"\0")


def read_image(data):
    h = data[:4096]
    assert h[:8] == b"ANDROID!" and struct.unpack_from("<II", h, 36) == (4096, 2)
    assert struct.unpack_from("<IQI", h, 1632) == (0, 0, 1660)
    assert struct.unpack_from("<I", h, 24)[0] == 0
    at = 4096
    parts = []
    for field in (8, 16, 1648):
        size = struct.unpack_from("<I", h, field)[0]
        parts.append(data[at:at + size])
        at += align(size)
    assert at <= len(data) and not any(data[at:])
    assert h[576:608] == image_id(*parts)
    return h, *parts


out = Path(__file__).resolve().parent
root = out.parent
original = (root / "test-258-ufs-bundle-autostart" / "test-258.img").read_bytes()
envelope = (root / "test-270-ack-labelled-overlay" / "test-270-ack-labelled-4.img").read_bytes()
assert digest(original) == "f46fdbecceac3690c840d2b818047aa74673d561a5dd08771933e0ef78f5b244"
assert digest(envelope) == "1cc8870b4084d45fa7c47e9dabf5f64c35c219cb22b71f8e5b935184a1dc79cd"
donor_h, kernel, ramdisk, old_dtb = read_image(original)
control_h, _, _, _ = read_image(envelope)
fdt = (out / "ack-labelled.dtb").read_bytes()
assert digest(fdt) == "a161794c17f8e7891ab63dd3c62d9b0f6f8d459789f6e8eee01cbaafe64770b6"
assert kernel[:2] == ramdisk[:2] == b"\x1f\x8b"
assert len(fdt) > len(old_dtb)
assert donor_h[608:1632].strip(b"\0") == b""  # Use the primary boot v2 command line field.

h = bytearray(control_h)
for field, part in zip((8, 16, 1648), (kernel, ramdisk, fdt), strict=True):
    struct.pack_into("<I", h, field, len(part))
h[64:576] = donor_h[64:576]
h[608:1632] = donor_h[608:1632]
h[576:608] = image_id(kernel, ramdisk, fdt)
data = bytes(h) + b"".join(part.ljust(align(len(part)), b"\0") for part in (kernel, ramdisk, fdt))
assert len(data) <= 100663296 == len(envelope)
data = data.ljust(len(envelope), b"\0")
path = out / "test-273-normal-android.img"
with path.open("xb") as stream:
    stream.write(data)
packed = path.read_bytes()
actual_h, actual_kernel, actual_ramdisk, actual_fdt = read_image(packed)
assert (actual_h, actual_kernel, actual_ramdisk, actual_fdt) == (bytes(h), kernel, ramdisk, fdt)
assert actual_h[64:576] == donor_h[64:576] and actual_h[12:16] == control_h[12:16]
assert actual_h[20:64] == control_h[20:64]
assert actual_h[1632:1648] == control_h[1632:1648]
assert actual_h[1652:] == control_h[1652:]
row = f"{digest(packed)}  {path.name}\n"
(out / "SHA256SUMS").write_text(row, encoding="ascii")
print(row, end="")
