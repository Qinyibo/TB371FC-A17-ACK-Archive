#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Cross-check the 8 GiB TB371FC live FDT against /proc/iomem and /proc/meminfo."""
import argparse
from pathlib import Path
import re
import subprocess


def require(ok, why):
    if not ok:
        raise ValueError(why)


def merged(entries):
    result = []
    for start, end in sorted(entries):
        require(end > start and start % 4096 == end % 4096 == 0, (start, end))
        if result:
            require(start >= result[-1][1], "overlapping ranges")
            if start == result[-1][1]:
                result[-1] = (result[-1][0], end)
                continue
        result.append((start, end))
    return result


def kib(entries):
    return sum(end - start for start, end in entries) // 1024


def audit(fdt, iomem, meminfo):
    def read(flag, path, *prop):
        return subprocess.check_output(["fdtget", flag, fdt, path, *prop], text=True).split()

    def cells(path, prop):
        return [int(s, 16) for s in read("-tx", path, prop)]

    def regs(path):
        words = cells(path, "reg")
        require(words and len(words) % 4 == 0, path)
        for i in range(0, len(words), 4):
            a, b, c, d = words[i:i + 4]
            addr = (a << 32) + b
            yield addr, addr + (c << 32) + d

    for node in ("/", "/reserved-memory"):
        for name in ("#address-cells", "#size-cells"):
            require(cells(node, name) == [2], (node, name))
    tlmm = "/soc@0/pinctrl@f100000"
    pdc = "/soc@0/interrupt-controller@b220000"
    require(cells(tlmm, "gpio-reserved-ranges") == [28, 4], "GPIO reservation")
    wake = cells(tlmm, "wakeup-parent")
    require(len(wake) == 1 and wake == cells(pdc, "phandle")
            and "qcom,sm8250-pdc" in read("-ts", pdc, "compatible"), "PDC")
    banks = merged(regs("/memory@80000000"))
    excluded = []
    for name in read("-l", "/reserved-memory"):
        node = "/reserved-memory/" + name
        props = read("-p", node)
        if "no-map" in props:
            require("status" not in props or read("-ts", node, "status") == ["okay"], node)
            excluded.extend(regs(node))
    blocked = merged(excluded)
    ram = merged((int(a, 16), int(b, 16) + 1) for a, b in re.findall(
        r"^([0-9a-f]+)-([0-9a-f]+) : System RAM$", iomem, re.M))
    require(ram and merged(ram + blocked) == banks, "FDT does not partition into RAM and no-map")
    require((0x1d3000000, 0x1d8000000) in blocked, "missing high guard")
    require(banks == [(0x80000000, 0xbbb00000), (0xc0000000, 0x280000000)], banks)
    info = dict(re.findall(r"^(MemTotal|CmaTotal):\s+(\d+) kB$", meminfo, re.M))
    total = int(info["MemTotal"])
    cma = int(info["CmaTotal"])
    require(7 * 1024**2 < total <= kib(ram) and 0 < cma < total, info)
    print(f"TLMM=1c 4 PDC={wake[0]:#x} no-map regions={len(excluded)}")
    print(f"KiB outside-FDT={8*1024**2-kib(banks)} banks={kib(banks)} "
          f"no-map={kib(blocked)} System-RAM={kib(ram)}")
    print(f"KiB MemTotal={total} kernel-and-reserved={kib(ram)-total} CmaTotal={cma}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("fdt", "iomem", "meminfo"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    audit(args.fdt, args.iomem.read_text(), args.meminfo.read_text())
