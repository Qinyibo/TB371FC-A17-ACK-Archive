import hashlib
from pathlib import Path
import re
import sys
import urllib.request
import zipfile

URL = 'https://dl.google.com/android/repository/sys-img/android/arm64-v8a-36_r02.zip'
SIZE = 810736863


class HTTPArchive:
    def __init__(self):
        self.offset = 0

    def tell(self):
        return self.offset

    def seek(self, offset, origin=0):
        self.offset = {0: 0, 1: self.offset, 2: SIZE}[origin] + offset
        return self.offset

    def seekable(self):
        return True

    def read(self, size=-1):
        end = SIZE if size < 0 else min(self.offset + size, SIZE)
        if end <= self.offset:
            return b''
        if end - self.offset > 32 * 1024 * 1024:
            raise ValueError('Range exceeds the ramdisk download limit')
        expected = f'bytes {self.offset}-{end - 1}/{SIZE}'
        url = f'{URL}?tb371fc_range={self.offset}-{end - 1}'
        request = urllib.request.Request(url, headers={'Range': f'bytes={self.offset}-{end - 1}'})
        with urllib.request.urlopen(request, timeout=25) as response:
            if response.status != 206 or response.headers.get('Content-Range') != expected:
                raise ValueError(f'Unexpected ZIP range: {response.status} {response.headers.get("Content-Range")}')
            data = response.read()
        if len(data) != end - self.offset:
            raise ValueError('Incomplete ZIP range')
        self.offset = end
        return data


def main():
    output = Path(sys.argv[1])
    with zipfile.ZipFile(HTTPArchive()) as archive:
        manifest = archive.infolist()
        (output / 'sdk-archive-paths.txt').write_text(''.join(f'{entry.file_size} {entry.filename}\n' for entry in manifest))
        selected = [entry for entry in manifest if re.fullmatch(r'[^/]+/(ramdisk\.img|source\.properties)', entry.filename)]
        if {Path(entry.filename).name for entry in selected} != {'ramdisk.img', 'source.properties'}:
            raise RuntimeError('Android SDK archive lacks the expected ramdisk')
        for entry in selected:
            data = archive.read(entry)
            path = output / Path(entry.filename).name
            path.write_bytes(data)
            print(hashlib.sha256(data).hexdigest(), path.name, len(data))
    (output / 'sdk-source.txt').write_text(URL + '\n')


if __name__ == '__main__':
    main()
