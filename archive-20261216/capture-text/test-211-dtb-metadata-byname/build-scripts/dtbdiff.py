#!/usr/bin/env python3
"""Content-level diff of two fdtdump(1) outputs.

The fdtdump header comments (lines starting with "// ") describe the blob
container (totalsize, offsets, string-table size), not device-tree content,
so they are excluded from the content diff and reported separately.

Exit status 0 means every --expect-* assertion held.
"""

import difflib
import sys


def load(path):
    header = []
    content = []
    with open(path, encoding="utf-8", errors="replace") as handle:
        for line in handle.read().splitlines():
            if line.startswith("// "):
                header.append(line)
            else:
                content.append(line)
    return header, content


def read_expected(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read().splitlines()


def main(argv):
    args = argv[1:]
    if len(args) < 2:
        print("usage: dtbdiff.py A B [--expect-removed N] [--expect-added N]"
              " [--expect-removed-file F] [--expect-added-file F]", file=sys.stderr)
        return 2

    path_a, path_b = args[0], args[1]
    expect_removed = None
    expect_added = None
    removed_file = None
    added_file = None
    i = 2
    while i < len(args):
        if args[i] == "--expect-removed":
            expect_removed = int(args[i + 1]); i += 2
        elif args[i] == "--expect-added":
            expect_added = int(args[i + 1]); i += 2
        elif args[i] == "--expect-removed-file":
            removed_file = args[i + 1]; i += 2
        elif args[i] == "--expect-added-file":
            added_file = args[i + 1]; i += 2
        else:
            print(f"unknown argument: {args[i]}", file=sys.stderr)
            return 2

    header_a, content_a = load(path_a)
    header_b, content_b = load(path_b)

    matcher = difflib.SequenceMatcher(a=content_a, b=content_b, autojunk=False)
    removed = []
    added = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        if tag in ("delete", "replace"):
            removed.extend(content_a[i1:i2])
        if tag in ("insert", "replace"):
            added.extend(content_b[j1:j2])

    print(f"# content-level diff: {path_a} -> {path_b}")
    print(f"# container header lines excluded from the content diff: "
          f"{len(header_a)} in A, {len(header_b)} in B")
    print(f"REMOVED={len(removed)}")
    print(f"ADDED={len(added)}")
    print("--- removed content lines ---")
    for line in removed:
        print(f"-{line}")
    print("--- added content lines ---")
    for line in added:
        print(f"+{line}")
    print("--- container header diff (informational) ---")
    for line in difflib.unified_diff(header_a, header_b, lineterm="", n=0):
        if line.startswith(("---", "+++", "@@")):
            continue
        print(line)

    ok = True
    if expect_removed is not None and len(removed) != expect_removed:
        print(f"FAIL: expected {expect_removed} removed content lines, got {len(removed)}")
        ok = False
    if expect_added is not None and len(added) != expect_added:
        print(f"FAIL: expected {expect_added} added content lines, got {len(added)}")
        ok = False
    if removed_file is not None:
        expected = read_expected(removed_file)
        if removed != expected:
            print(f"FAIL: removed content lines != {removed_file}")
            print(f"  expected: {expected!r}")
            print(f"  actual:   {removed!r}")
            ok = False
        else:
            print(f"OK: removed content lines match {removed_file} exactly")
    if added_file is not None:
        expected = read_expected(added_file)
        if added != expected:
            print(f"FAIL: added content lines != {added_file}")
            print(f"  expected: {expected!r}")
            print(f"  actual:   {added!r}")
            ok = False
        else:
            print(f"OK: added content lines match {added_file} exactly")
    if ok:
        print("RESULT: PASS")
    else:
        print("RESULT: FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
