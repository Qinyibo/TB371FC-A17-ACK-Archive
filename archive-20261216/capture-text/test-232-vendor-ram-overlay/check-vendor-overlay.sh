#!/bin/bash
set -euo pipefail
out=/mnt/d/capture/test-232-vendor-ram-overlay
stock=/mnt/d/capture/test-219-ack-fbe-scratch-data/vendor-a-before.img
candidate=/mnt/d/capture/test-228-ueventd-lights/vendor-228.img
printf '%s  %s\n' b08b1c213f00078be587f28bfeed298f2db80f1e36f463d266d28f38d25cd016 "$stock" \
    860d4db8e35ab7a3ef587753916831ab6b552e5a9bf04e07248265d699d5858d "$candidate" | sha256sum -c
w=$(mktemp -d)
cleanup() {
    for dir in vendor vendor layer donor; do
        if mountpoint -q "$w/$dir"; then umount "$w/$dir"; fi
    done
}
trap cleanup EXIT
for dir in vendor layer donor stage; do mkdir "$w/$dir"; done
mount -t erofs -o ro,loop "$stock" "$w/vendor"
mount -t erofs -o ro,loop "$candidate" "$w/donor"
mkdir "$w/stage/etc"
python3 -B - "$w/donor" "$w/stage" <<'PY'
import os
from pathlib import Path
import shutil
import sys

source, target = (Path(p) for p in sys.argv[1:])
for relative in (".", "etc"):
    info = (source / relative).stat()
    os.chown(target / relative, info.st_uid, info.st_gid)
    shutil.copystat(source / relative, target / relative)
PY
(cd "$w/donor"; cp -a --parents etc/fstab.qcom etc/fstab.tb371fc etc/ueventd.rc "$w/stage")
mkfs.erofs --quiet --preserve-mtime --mount-point=/vendor "$w/vendor-overlay.erofs" "$w/stage"
mount -t erofs -o ro,loop "$w/vendor-overlay.erofs" "$w/layer"
mount -t overlay overlay -o "ro,lowerdir=$w/layer:$w/vendor" "$w/vendor"
findmnt -n -o FSTYPE,OPTIONS --target "$w/vendor"
python3 -B - "$w/vendor" "$w/donor" <<'PY'
import hashlib
import os
from pathlib import Path
import stat
import sys

def fingerprint(path):
    info = path.lstat()
    values = (info.st_mode, info.st_uid, info.st_gid,
              sorted((key, os.getxattr(path, key, follow_symlinks=False))
                     for key in os.listxattr(path, follow_symlinks=False)))
    if stat.S_ISREG(info.st_mode):
        with path.open("rb") as source:
            return (*values, hashlib.file_digest(source, "sha256").digest())
    if stat.S_ISLNK(info.st_mode):
        return (*values, os.readlink(path))
    return values

def inventory(root):
    return {str(path.relative_to(root)): fingerprint(path)
            for path in (root, *root.rglob("*"))}

mounted, donor = (inventory(Path(p)) for p in sys.argv[1:])
if mounted != donor:
    diffs = sorted(k for k in mounted.keys() | donor.keys() if mounted.get(k) != donor.get(k))
    raise SystemExit(f"Overlay differences ({len(diffs)}): {diffs[:12]}")
print(f"Overlay matched {len(donor)} entries (bytes, owner, mode and xattrs)")
PY
read -r first < <(stat -c %i "$w/vendor/etc/fstab.qcom")
test "$first" = "$(stat -c %i "$w/vendor/etc/fstab.tb371fc")"
install -m0644 "$w/vendor-overlay.erofs" "$out"
(cd "$out"; sha256sum vendor-overlay.erofs > SHA256SUMS; wc -c vendor-overlay.erofs; cat SHA256SUMS)
