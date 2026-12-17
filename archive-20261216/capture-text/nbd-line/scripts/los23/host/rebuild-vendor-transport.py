#!/usr/bin/env python3
"""Verify and reconstruct the EROFS delta as a disposable CDC transport file."""
import argparse
import gzip
import hashlib
from pathlib import Path
import shutil
import struct
import tempfile


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("delta", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if digest(args.base) != "fc52e85c6259cc0e634a6f481a07e48daf459ca0abc9ca4ebfe913c60a57303f":
        raise RuntimeError("Unrecognized vendor B input")
    sums = {name: checksum for checksum, name in (
        row.split() for row in (args.delta / "delta.sha256").read_text().splitlines()
    )}
    prefix = args.delta / "vendor-prefix.patch"
    tail = args.delta / "vendor-tail.gz"
    for path in (prefix, tail):
        if digest(path) != sums[path.name]:
            raise RuntimeError(f"Invalid delta SHA-256: {path.name}")
    images = {name: checksum for checksum, name in (
        row.split() for row in (args.candidate / "images.sha256").read_text().splitlines()
    )}
    with tempfile.TemporaryDirectory(dir=args.output.parent) as directory:
        image = Path(directory) / "vendor.raw"
        shutil.copyfile(args.base, image)
        base_size = image.stat().st_size
        last_offset = -1
        with image.open("r+b") as raw, prefix.open("rb") as changes:
            while record := changes.read(4104):
                if len(record) != 4104:
                    raise RuntimeError("Incomplete vendor block record")
                offset, = struct.unpack_from("<Q", record)
                if offset <= last_offset or offset % 4096 or offset + 4096 > base_size:
                    raise RuntimeError("Invalid vendor block offset")
                raw.seek(offset)
                raw.write(record[8:])
                last_offset = offset
            raw.seek(base_size)
            with gzip.open(tail, "rb") as extra:
                shutil.copyfileobj(extra, raw)
        if digest(image) != images["vendor.raw"]:
            raise RuntimeError("Vendor image SHA-256 differs from the candidate")
        compressed = Path(directory) / "vendor.gz"
        with image.open("rb") as source, compressed.open("wb") as output:
            with gzip.GzipFile(filename="", mode="wb", fileobj=output, mtime=0, compresslevel=1) as transport:
                shutil.copyfileobj(source, transport)
        compressed.replace(args.output)
    print(f"{digest(args.output)}  {args.output.name}")


if __name__ == "__main__":
    main()
