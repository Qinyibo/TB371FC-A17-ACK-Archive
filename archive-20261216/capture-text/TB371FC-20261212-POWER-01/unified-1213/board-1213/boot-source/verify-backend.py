#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the compiled Qualcomm partition tables without opening any device."""
from hashlib import sha256
from pathlib import Path
import argparse
import re
import subprocess

# C208 .rodata offsets and structure counts from the corresponding memcpy
# sites. Only exact reference files are meaningful with these offsets.
SLOTS = ("libboot_control_qti.so", "017c26d0b43476e9391c9a756644243c133cbb2961192569791d46de0d12924f",
         0x8842, 39)
SWAPS = ("librecovery_updater.so", "d27c126c6fe62216abbef8623f7090e77179061dc9afaeeb1c47d6fb547e6b8d",
         0x62fb, 33)
WIDTH = 72


def reference(libdir, spec):
    name, digest, offset, count = spec
    buf = (libdir / name).read_bytes()
    if sha256(buf).hexdigest() != digest:
        raise ValueError(f"unexpected reference: {name}")
    return buf[offset:offset + count * WIDTH]


def names(table):
    return [table[i:i + WIDTH].rstrip(b"\0").decode("ascii")
            for i in range(0, len(table), WIDTH)]


def verify(libdir, path):
    data = path.read_bytes()
    if data[:6] != b"\x7fELF\x02\x01" or data[18:20] != b"\xb7\x00":
        raise ValueError("expected an AArch64 ELF64 little-endian executable")
    dynamic = subprocess.check_output(["readelf", "-dW", path], text=True)
    for name, *_ in (SLOTS, SWAPS):
        if name in dynamic:
            raise ValueError(f"still linked to {name}")
    phdr = subprocess.check_output(["readelf", "-lW", path], text=True)
    loads = [int(row.split()[-1], 16) for row in phdr.splitlines() if row.strip().startswith("LOAD ")]
    if not loads or min(loads) < 16384 or "INTERP" not in phdr:
        raise ValueError(("interpreter or PT_LOAD alignment", loads))
    print("AArch64 PT_LOAD", loads, "SHA256", sha256(data).hexdigest())
    slots, swaps = reference(libdir, SLOTS), reference(libdir, SWAPS)
    if not slots.startswith(swaps) or len(set(names(slots))) != SLOTS[-1]:
        raise ValueError("invalid reference profile")
    # Every table starts at xbl. A swap table may share a prefix with
    # AB_PTN_LIST. Reject longer, shorter or reordered copies as well.
    offsets = [m.start() for m in re.finditer(re.escape(slots[:WIDTH]), data)]
    matched = set()
    for start in offsets:
        end = start
        while re.fullmatch(rb"[a-zA-Z0-9_-]+\x00+", data[end:end + WIDTH]):
            end += WIDTH
        table = data[start:end]
        if table not in (slots, swaps):
            raise ValueError(("unexpected table at", hex(start), names(table)))
        matched.add(table)
        print(hex(start), len(table) // WIDTH, "partition names match C208")
    if slots not in matched:
        raise ValueError("missing C208 slot table")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference_lib64", type=Path)
    parser.add_argument("executable", type=Path)
    args = parser.parse_args()
    verify(args.reference_lib64, args.executable)
