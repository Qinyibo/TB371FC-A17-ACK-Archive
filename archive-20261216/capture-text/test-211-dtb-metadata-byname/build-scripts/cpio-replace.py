#!/usr/bin/env python3
"""Replace or extract one member inside a newc (070701) cpio archive.

Replacing copies every other member through byte-for-byte (header, name,
padding and data), so the archive diff is exactly the replaced member.

Usage:
  cpio-replace.py --archive IN --name NAME --content FILE [--out OUT]
  cpio-replace.py --archive IN --name NAME --extract-to FILE
"""

import argparse
import sys

MAGIC = b"070701"
HEADER_SIZE = 110
FIELD_COUNT = 13


def parse_entries(data):
    offset = 0
    while offset < len(data):
        if data[offset:offset + 6] != MAGIC:
            raise ValueError(f"bad cpio magic at offset {offset}")
        raw = data[offset + 6:offset + HEADER_SIZE]
        if len(raw) != 8 * FIELD_COUNT:
            raise ValueError(f"truncated cpio header at offset {offset}")
        fields = [int(raw[i * 8:(i + 1) * 8], 16) for i in range(FIELD_COUNT)]
        namesize = fields[11]
        name_start = offset + HEADER_SIZE
        name = data[name_start:name_start + namesize - 1].decode("utf-8", "replace")
        name_end = (name_start + namesize + 3) & ~3
        filesize = fields[6]
        data_start = name_end
        data_end = data_start + filesize
        data_end_aligned = (data_end + 3) & ~3
        yield {
            "offset": offset,
            "fields": fields,
            "name": name,
            "header": data[offset:offset + HEADER_SIZE],
            "name_block": data[name_start:name_end],
            "data": data[data_start:data_end],
            "next": data_end_aligned,
        }
        if name == "TRAILER!!!":
            return
        offset = data_end_aligned


def build_header(fields, filesize, check_mode):
    out = list(fields)
    out[6] = filesize
    out[12] = 0
    if check_mode == "preserve":
        out[12] = fields[12]
    else:
        out[12] = sum(out)
    return MAGIC + b"".join(b"%08X" % value for value in out)


def main(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--content")
    parser.add_argument("--extract-to")
    parser.add_argument("--out")
    parser.add_argument("--check-mode", choices=("recompute", "preserve"),
                        default="recompute",
                        help="recompute: write the newc checksum of the changed "
                             "member; preserve: keep the original checksum "
                             "field (used for the byte-identical round trip "
                             "validation)")
    args = parser.parse_args(argv[1:])

    with open(args.archive, "rb") as handle:
        data = handle.read()

    if args.extract_to:
        for entry in parse_entries(data):
            if entry["name"] == args.name:
                with open(args.extract_to, "wb") as handle:
                    handle.write(entry["data"])
                return 0
        raise SystemExit(f"error: member {args.name!r} not found")

    if not args.content:
        raise SystemExit("error: --content or --extract-to is required")
    with open(args.content, "rb") as handle:
        content = handle.read()

    out = bytearray()
    replaced = 0
    tail_start = None
    for entry in parse_entries(data):
        if entry["name"] == args.name:
            out += build_header(entry["fields"], len(content), args.check_mode)
            out += entry["name_block"]
            out += content
            out += b"\x00" * ((-len(content)) % 4)
            replaced += 1
        else:
            out += data[entry["offset"]:entry["next"]]
        tail_start = entry["next"]
    if replaced != 1:
        raise SystemExit(f"error: member {args.name!r} found {replaced} times")
    # keep any trailing padding that follows the TRAILER!!! entry
    if tail_start is not None and tail_start < len(data):
        out += data[tail_start:]

    if args.out:
        with open(args.out, "wb") as handle:
            handle.write(out)
    else:
        sys.stdout.buffer.write(out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
