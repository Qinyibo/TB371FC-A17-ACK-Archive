import hashlib
import io
import json
import os
import urllib.request
import zipfile
from pathlib import Path

URL = "https://dl.google.com/android/repository/sys-img/android/arm64-v8a-36_r02.zip"
SIZE = 810736863
MAX_MEMBER = 24 * 1024**2

class RangeReader(io.RawIOBase):
    def __init__(self):
        self.pos = 0

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=os.SEEK_SET):
        self.pos = {os.SEEK_SET: 0, os.SEEK_CUR: self.pos, os.SEEK_END: SIZE}[whence] + offset
        if self.pos < 0:
            raise OSError("negative seek")
        return self.pos

    def read(self, count=-1):
        count = SIZE - self.pos if count < 0 else min(count, SIZE - self.pos)
        if count <= 0:
            return b""
        if count > MAX_MEMBER:
            raise OSError("unexpected large request")
        end = self.pos + count - 1
        req = urllib.request.Request(URL, headers={"Range": f"bytes={self.pos}-{end}"})
        with urllib.request.urlopen(req, timeout=20) as response:
            expected = f"bytes {self.pos}-{end}/{SIZE}"
            if response.status != 206 or response.headers.get("Content-Range") != expected:
                raise OSError("server did not return the exact ZIP range")
            data = response.read(count + 1)
        if len(data) != count:
            raise OSError("short or overlong ZIP range")
        self.pos += count
        return data

with zipfile.ZipFile(RangeReader()) as archive:
    members = [n for n in archive.namelist() if n.endswith(("/ramdisk.img", "/init_boot.img"))]
    print("RAM disk members:", members)
    if len(members) != 1:
        raise SystemExit("expected one Android 16 ARM64 ramdisk")
    member = archive.getinfo(members[0])
    if not 0 < member.file_size <= MAX_MEMBER:
        raise SystemExit("unexpected ramdisk size")
    data = archive.read(member)
    path = Path(__file__).with_name("android16-sdk-arm64-ramdisk.img")
    with path.open("xb") as out:
        out.write(data)
    print(json.dumps({"source": URL, "member": member.filename, "zip_crc32": f"{member.CRC:08x}",
                      "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}, indent=2))
