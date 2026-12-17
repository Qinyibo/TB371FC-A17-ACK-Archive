import hashlib
from pathlib import Path
import struct

capture=Path(r"D:/capture")
out=capture/"test-242-stock-boot-v2-version-control"
base=capture/"test-237-gzip-normal-control/test-237.img"
stock=capture/"test-216-419-normal-positive-control/control.img"
original=base.read_bytes()
reference=stock.read_bytes()
assert hashlib.sha256(original).hexdigest()=="61245d76d1ea588b45f0afadeaf53e146353d6937e204be1ba8a20fa127397f1"
assert hashlib.sha256(reference).hexdigest()=="cf8336ce99ff84008b8686ddcbc33fb82ec5dbb73ca36be4e8d83ba4ab1a111b"
assert len(original)==len(reference)==100663296
for img in (original,reference):
    assert img[:8]==b"ANDROID!" and struct.unpack_from("<II", img, 36)==(4096,2)
version=44
assert struct.unpack_from("<I",original,version)[0]==0xc75d263c
assert struct.unpack_from("<I",reference,version)[0]==0x16000182
image=original[:version]+reference[version:version+4]+original[version+4:]
assert image[:version]==original[:version] and image[version+4:]==original[version+4:]
digest=hashlib.sha256(image).hexdigest()
with (out/"test-242.img").open("xb") as f:
    f.write(image)
(out/"SHA256SUMS").write_text(f"{digest}  test-242.img\n",encoding="ascii")
print(f"{len(image)} bytes, SHA256 {digest}; 0x{version:x} OS/SPL {original[version:version+4].hex()} -> {image[version:version+4].hex()}")
