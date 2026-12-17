#!/usr/bin/env python3
"""Print a member manifest (name, mode, size, sha256) of newc cpio archives."""

import hashlib
import importlib.util
import os
import sys

spec = importlib.util.spec_from_file_location(
    "cpio_replace", os.path.join(os.path.dirname(os.path.abspath(__file__)), "cpio-replace.py"))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def main(argv):
    if len(argv) < 2:
        print("usage: cpio-manifest.py ARCHIVE...", file=sys.stderr)
        return 2
    for path in argv[1:]:
        with open(path, "rb") as handle:
            data = handle.read()
        print(f"# archive {path} ({len(data)} bytes)")
        for entry in module.parse_entries(data):
            digest = hashlib.sha256(entry["data"]).hexdigest()
            print(f"{entry['name']}\t{entry['fields'][1]:06o}\t"
                  f"{entry['fields'][6]}\t{digest}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
