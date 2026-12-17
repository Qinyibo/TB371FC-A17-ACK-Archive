from pathlib import Path
import hashlib
import os
import stat
import sys


def describe(root):
    for path in (root, *sorted(root.rglob("*"))):
        relpath = path.relative_to(root).as_posix()
        info = path.lstat()
        attrs = tuple(
            (key, os.getxattr(path, key, follow_symlinks=False))
            for key in sorted(os.listxattr(path, follow_symlinks=False))
        )
        yield relpath, (info.st_mode, info.st_uid, info.st_gid, info.st_rdev, attrs)


original, readback = map(Path, sys.argv[1:])
old, new = dict(describe(original)), dict(describe(readback))
if old.keys() != new.keys():
    raise SystemExit(f"Directory entries differ: {sorted(old.keys() ^ new.keys())}")
if old != new:
    raise SystemExit(f"Ownership, mode or attrs differ: {[name for name in old if old[name] != new[name]]}")
compared = 0
for name, (mode, *_) in old.items():
    first, second = original / name, readback / name
    if stat.S_ISLNK(mode) and os.readlink(first) != os.readlink(second):
        raise SystemExit(f"{name}: symlink target differed")
    if stat.S_ISREG(mode) and name != "etc/fstab.qcom":
        with first.open("rb") as a, second.open("rb") as b:
            if hashlib.file_digest(a, "sha256").digest() != hashlib.file_digest(b, "sha256").digest():
                raise SystemExit(f"{name}: file content differed")
        compared += 1
print(f"{len(old)} entries have the same metadata and xattrs; {compared} unchanged regular files match")
