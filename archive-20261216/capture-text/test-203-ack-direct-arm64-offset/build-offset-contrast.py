from hashlib import sha1, sha256
from pathlib import Path
import struct

out = Path(__file__).resolve().parent
base = Path("D:/capture/test-200-ack-short-cmdline-normal/test-200.img")
source = base.read_bytes()
assert len(source) == 57110528
assert sha256(source).hexdigest() == "4ee5d7e0651f7b89bc5aed827497658fc403da1c3c85deba029d3139259eb5b0"
assert source.startswith(b"ANDROID!")
kernel_size, ramdisk_size, second_size = struct.unpack_from("<I4xI4xI", source, 8)
page_size, version = struct.unpack_from("<II", source, 36)
recovery_dtbo_size = struct.unpack_from("<I", source, 1632)[0]
dtb_size = struct.unpack_from("<I", source, 1648)[0]
assert (kernel_size, ramdisk_size, second_size, page_size, version, recovery_dtbo_size, dtb_size) == (
    49399816, 7581884, 0, 4096, 2, 0, 115016
)
align = lambda n: (n + page_size - 1) // page_size * page_size
kernel = page_size
ramdisk = kernel + align(kernel_size)
dtb = ramdisk + align(ramdisk_size)
assert source[kernel + 56:kernel + 60] == b"ARMd"
assert struct.unpack_from("<Q", source, kernel + 8)[0] == 0

def android_id(data):
    digest = sha1()
    for offset, size in ((kernel, kernel_size), (ramdisk, ramdisk_size), (dtb, second_size),
                         (dtb, recovery_dtbo_size), (dtb, dtb_size)):
        digest.update(data[offset:offset + size])
        digest.update(struct.pack("<I", size))
    return digest.digest()

assert source[576:596] == android_id(source), "Unexpected boot header ID packing"
image = bytearray(source)
struct.pack_into("<Q", image, kernel + 8, 0x80000)
image[576:596] = android_id(image)
assert len(image) == len(source)
assert all(576 <= i < 596 or kernel + 8 <= i < kernel + 16
           for i, (a, b) in enumerate(zip(source[:kernel+64], image[:kernel+64])) if a != b)
assert source[kernel + 64:] == image[kernel + 64:]
destination = out / "test-203.img"
with destination.open("xb") as handle:
    handle.write(image)
digest = sha256(image).hexdigest()
(out / "SHA256SUMS").write_text(f"{digest}  {destination.name}\n")
print(f"{destination} {len(image)} B SHA-256 {digest}", flush=True)