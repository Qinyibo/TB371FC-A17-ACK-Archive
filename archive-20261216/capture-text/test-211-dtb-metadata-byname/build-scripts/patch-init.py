#!/usr/bin/env python3
"""Insert the ACK211 early-marker block into the initramfs /init script.

The block is inserted immediately after the sysfs mount, i.e. as the first
thing the initramfs init does once /sys is available.  At that point the
kernel is running and the USB CDC gadget has not been created yet.
"""

import argparse
import sys

ANCHOR = b'"$bb" mount -t sysfs sysfs /sys || stop \'could not mount sysfs\'\n'


def main(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("--src", required=True)
    parser.add_argument("--block", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv[1:])

    with open(args.src, "rb") as handle:
        source = handle.read()
    with open(args.block, "rb") as handle:
        block = handle.read()

    count = source.count(ANCHOR)
    if count != 1:
        raise SystemExit(f"error: anchor found {count} times, expected exactly 1")

    patched = source.replace(ANCHOR, ANCHOR + block)
    with open(args.out, "wb") as handle:
        handle.write(patched)
    print(f"init: {len(source)} -> {len(patched)} bytes "
          f"(+{len(patched) - len(source)} bytes of marker code)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
