"""Verify the actual filesystem against C208 readback, board source and kernel."""
from pathlib import Path
import csv
import sys

pins = {}
for row in Path(__file__).with_name("C208-ssc.sha256").read_text().splitlines():
    sha, name = row.split("  ")
    if name in pins or len(sha) != 64:
        sys.exit(f"Invalid reference for {name}")
    pins[name] = sha
if len(pins) != 17:
    sys.exit("Expected 17 entries from C208")

board, kernel, elf = map(Path, sys.argv[1:])
if "CONFIG_ARM64_4K_PAGES=y" not in kernel.read_text().splitlines():
    sys.exit("No SSC exemptions on a non-4K kernel")
rows = board.read_text().splitlines()
for name, sha in pins.items():
    if rows.count(f"vendor/{name}|{sha}") != 1:
        sys.exit(f"Changed or unpinned board input: {name}")
present = set()
with elf.open() as src:
    for row in csv.DictReader(src, delimiter="\t"):
        name = row["path"]
        if name in present or row["arch"] != "EM_AARCH64" or row["cls"] != "64":
            sys.exit(f"Invalid ABI or duplicate: {name}")
        present.add(name)
        if name in pins:
            if (pins[name], "0", "0x1000") != (row["sha256"], row["page16"], row["min_align"]):
                sys.exit(f"SSC ELF changed; review its exemption: {name}")
        elif row["page16"] != "1":
            sys.exit(f"Unauthorized PT_LOAD exception: {name}")
missing = pins.keys() - present
if missing:
    sys.exit(f"Missing SSC inputs: {sorted(missing)}")
print(f"AP ELFs {len(present)}: {len(present)-len(pins)} 16K aligned, {len(pins)} C208 SSC identical, no extra exceptions")
