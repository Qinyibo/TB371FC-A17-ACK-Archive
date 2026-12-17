import hashlib
from pathlib import Path
import struct
import sys

base_path, kernel_path, target_path = map(Path, sys.argv[1:])
base = base_path.read_bytes()
assert hashlib.sha256(base).hexdigest() == "cf8336ce99ff84008b8686ddcbc33fb82ec5dbb73ca36be4e8d83ba4ab1a111b"
assert base[:8] == b"ANDROID!" and len(base) == 100663296
kernel_size, _, ramdisk_size, _, second_size, _, _, page, version = struct.unpack_from("<9I", base, 8)
rdtbo_size, rdtbo_off, header_size, dtb_size = struct.unpack_from("<IQII", base, 1632)
assert (page, version, second_size, rdtbo_size, rdtbo_off, header_size) == (4096, 2, 0, 0, 0, 1660)

def aligned(size):
    return (size + page - 1) // page * page

def pad(data):
    return data.ljust(aligned(len(data)), b"\0")

def boot_id(parts):
    id = hashlib.sha1(usedforsecurity=False)
    for data in parts:
        id.update(data)
        id.update(struct.pack("<I", len(data)))
    return id.digest().ljust(32, b"\0")

ramdisk_offset = page + aligned(kernel_size)
dtb_offset = ramdisk_offset + aligned(ramdisk_size)
ramdisk = base[ramdisk_offset:ramdisk_offset + ramdisk_size]
dtb = base[dtb_offset:dtb_offset + dtb_size]
old_kernel = base[page:page + kernel_size]
assert boot_id((old_kernel, ramdisk, b"", b"", dtb)) == base[576:608]
assert not any(base[dtb_offset + aligned(dtb_size):])
kernel = kernel_path.read_bytes()
assert kernel[8:16] == old_kernel[8:16] and kernel[24:64] == old_kernel[24:64]
assert struct.unpack_from("<I", kernel)[0] & 0xFC000000 == 0x14000000
assert b"TB371FC_STOCK_SPLASH sspp=" in kernel
header = bytearray(base[:page])
struct.pack_into("<I", header, 8, len(kernel))
header[576:608] = boot_id((kernel, ramdisk, b"", b"", dtb))
assert header[:8] == base[:8] and header[12:576] == base[12:576] and header[608:] == base[608:page]
packed = (bytes(header) + pad(kernel) + pad(ramdisk) + pad(dtb)).ljust(len(base), b"\0")
assert len(packed) == len(base)
assert packed[page:page + len(kernel)] == kernel
start = page + aligned(len(kernel))
assert packed[start:start + len(ramdisk)] == ramdisk
start += aligned(len(ramdisk))
assert packed[start:start + len(dtb)] == dtb
with target_path.open("xb") as sink:
    sink.write(packed)
digest = hashlib.sha256(packed).hexdigest()
target_path.with_name("boot.sha256").write_text(f"{digest}  {target_path.name}\n", encoding="ascii")
print(f"{target_path.name}: {len(packed)} bytes sha256={digest}, kernel bytes={len(kernel)}")
