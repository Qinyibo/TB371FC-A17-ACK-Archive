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


root = Path(sys.argv[1])
allowed = {
    "system": ("fstab.tb371fc", None, "system/etc/init/init.tb371fc-native.rc"),
    "vendor": (None, "etc/fstab.tb371fc", "etc/fstab.qcom"),
}
for tree, (removed, added, edited) in allowed.items():
    original, readback = root / tree / "original", root / tree / "readback"
    before, after = dict(describe(original)), dict(describe(readback))
    expected = set(before)
    if removed:
        expected.remove(removed)
    if added:
        expected.add(added)
    if expected != after.keys():
        raise SystemExit(f"{tree}: unexpected directory delta: {sorted(expected ^ after.keys())}")
    compared = 0
    for name, attrs in before.items():
        if name == removed:
            continue
        if attrs != after[name]:
            raise SystemExit(f"{tree}/{name}: ownership, mode or xattrs changed")
        mode = attrs[0]
        first, second = original / name, readback / name
        if stat.S_ISLNK(mode) and os.readlink(first) != os.readlink(second):
            raise SystemExit(f"{tree}/{name}: symlink target changed")
        if stat.S_ISREG(mode) and name != edited:
            with first.open("rb") as a, second.open("rb") as b:
                if hashlib.file_digest(a, "sha256").digest() != hashlib.file_digest(b, "sha256").digest():
                    raise SystemExit(f"{tree}/{name}: file content changed")
            compared += 1
    planned = root / tree / "overlay" / edited
    if planned.read_bytes() != (readback / edited).read_bytes():
        raise SystemExit(f"{tree}/{edited}: planned replacement did not survive repack")
    if added and (readback / edited).stat().st_ino != (readback / added).stat().st_ino:
        raise SystemExit("fstab alias is not a hardlink to the canonical fstab")
    print(f"{tree}: {len(after)} entries; {compared} unchanged regular files verified")
