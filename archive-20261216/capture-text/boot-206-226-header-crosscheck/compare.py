import hashlib
import pathlib
import struct

files = [
    "test-206-direct-ack-vbmeta-uevents/test-206.img",
    "test-213-ack-f2fs-ro/test-213.img",
    "test-222-ack-fbe-quota/test-222.img",
    "test-226-ack-fbe-panel/test-226.img",
]
for name in files:
    path = pathlib.Path("D:/capture", name)
    content = path.read_bytes()
    fields = struct.unpack_from("<10I", content, 8)
    kernel, kaddr, ramdisk, raddr, second, saddr, tags, pagesize, version, osver = fields
    assert content[:8] == b"ANDROID!" and version == 2
    def aligned(n):
        return (n + pagesize - 1) // pagesize * pagesize
    kr = pagesize
    rd = kr + aligned(kernel)
    dt = rd + aligned(ramdisk)
    assert second == 0 and struct.unpack_from("<I", content, 1632)[0] == 0
    dt_size, dt_addr = struct.unpack_from("<IQ", content, 1648)
    assert content[dt:dt+4] == bytes.fromhex("d00dfeed")
    digest = lambda a: hashlib.sha256(a).hexdigest()
    print(name)
    if kernel > 0x40:
        arm64_size = struct.unpack_from("<Q", content, kr + 0x10)[0]
        print(f"  kernel offset={kr:#x} bytes={kernel} image_size={arm64_size:#x} sha256={digest(content[kr:kr+kernel])}")
    print(f"  ramdisk offset={rd:#x} bytes={ramdisk} sha256={digest(content[rd:rd+ramdisk])}")
    print(f"  dtb offset={dt:#x} bytes={dt_size} address={dt_addr:#x} sha256={digest(content[dt:dt+dt_size])}")
    print(f"  hdr kaddr={kaddr:#x} raddr={raddr:#x} saddr={saddr:#x} tags={tags:#x} osver={osver:#x} page={pagesize}")