#!/usr/bin/env python3
"""Compare the vendor Codec2 build closure with the old physical vendor."""

import hashlib
import re
import subprocess
import sys
from collections import deque
from pathlib import Path


product = Path(sys.argv[1])
baseline = Path(sys.argv[2])
v4l2 = Path(sys.argv[3])
entry = product / 'vendor/bin/hw/android.hardware.media.c2-default-service'
qpr_vendor = product / 'vendor/lib64'
old_vendor = baseline / 'lib64'
pending = deque([entry])
visited = set()


def dependencies(path):
    elf = subprocess.run(['readelf', '-d', str(path)], check=True, text=True, capture_output=True)
    return re.findall(r'\(NEEDED\).*\[([^]]+)\]', elf.stdout)


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


while pending:
    source = pending.popleft()
    if source.name in visited:
        continue
    visited.add(source.name)
    present = old_vendor / source.name
    relation = 'missing-old-vendor'
    if present.is_file():
        relation = 'same' if digest(source) == digest(present) else 'different-old-vendor'
    print(f'{source.name}\t{relation}\t{digest(source)}\t{source}')
    for name in dependencies(source):
        candidate = v4l2 if name == v4l2.name else qpr_vendor / name
        if candidate.is_file():
            pending.append(candidate)
        else:
            print(f'needed-outside-qpr2-vendor\t{source.name}\t{name}')
