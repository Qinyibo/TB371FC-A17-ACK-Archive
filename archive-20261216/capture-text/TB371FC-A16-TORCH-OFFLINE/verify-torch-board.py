#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Strict offline FDT delta check; never talks to the tablet."""
import hashlib
import struct
import sys
from pathlib import Path

ROOT = "/soc@0/spmi@c440000"
P4 = ROOT + "/pmic@4"
P5 = ROOT + "/pmic@5"
CTL = P5 + "/led-controller@d300"
LED = CTL + "/led-0"
BASE_HASH = "bbc2bc8c09bb4e754551fc72edfc4212be2b566f028ff8c980ba2182184d85b8"

def parse(p):
    data = p.read_bytes()
    magic, length, off_data, off_str, off_rsv, ver, compat, cpu, nstr, ndata = struct.unpack_from(">10I", data)
    assert (magic, ver, compat, length) == (0xd00dfeed, 17, 16, len(data)), p
    assert off_data + ndata <= length and off_str + nstr <= length
    cursor = off_data
    stack = []
    nodes = {}
    while cursor < off_data + ndata:
        token, = struct.unpack_from(">I", data, cursor)
        cursor += 4
        if token == 1:
            end = data.index(0, cursor, off_data + ndata)
            stack.append(data[cursor:end].decode("ascii"))
            cursor = (end + 4) & ~3
            name = "/" if stack == [""] else "/".join(stack)
            assert name not in nodes, name
            nodes[name] = {}
        elif token == 2:
            assert stack
            stack.pop()
        elif token == 3:
            assert stack
            size, idx = struct.unpack_from(">II", data, cursor)
            cursor += 8
            assert cursor + size <= off_data + ndata and idx < nstr
            key = data[off_str + idx:data.index(0, off_str + idx, off_str + nstr)].decode("ascii")
            node = nodes["/" if stack == [""] else "/".join(stack)]
            assert key not in node, key
            node[key] = data[cursor:cursor + size]
            cursor = (cursor + size + 3) & ~3
        elif token == 4:
            pass
        elif token == 9:
            assert not stack
            return data, nodes
        else:
            raise ValueError(f"invalid FDT token {token}")
    raise ValueError("missing FDT_END")

assert len(sys.argv) == 3, "usage: verify-torch-board.py BOOT_BASE.dtb OUTPUT.dtb"
assert sys.flags.optimize == 0, "do not disable assertions"
base_raw, base = parse(Path(sys.argv[1]))
candidate_raw, cand = parse(Path(sys.argv[2]))
assert hashlib.sha256(base_raw).hexdigest() == BASE_HASH, "unverified base DTB"
assert b"lenovo,tb371fc\0" in base["/"]["compatible"]
cells = lambda *xs: struct.pack(">" + "I" * len(xs), *xs)
pmic = lambda sid: {"compatible": b"qcom,pm8150l\0qcom,spmi-pmic\0", "reg": cells(sid, 0),
                    "#address-cells": cells(1), "#size-cells": cells(0)}
expected = {
    P4: pmic(4), P5: pmic(5),
    CTL: {"compatible": b"qcom,pm8150l-flash-led\0qcom,spmi-flash-led\0", "reg": cells(0xd300),
          "status": b"okay\0"},
    LED: {"color": cells(0), "function": b"torch\0", "default-state": b"off\0",
          "led-sources": cells(1), "led-max-microamp": cells(50000)},
}
assert set(cand) - set(base) == set(expected), "unexpected new nodes"
assert set(base) <= set(cand), "missing baseline nodes"
for name, props in base.items():
    assert props == cand[name], f"baseline node changed: {name}"
for name, props in expected.items():
    assert cand[name] == props, f"unexpected properties: {name}"
print("PASS: exactly four torch nodes added, 50mA cap, no strobe or baseline modifications")
print(hashlib.sha256(candidate_raw).hexdigest())

