#!/bin/bash
set -euo pipefail
image=/mnt/d/capture/test-182-ack-ufs-payloads/images/vendor.img
root=$(mktemp -d /var/tmp/tb371fc-vendor-overlay.XXXXXX)
mkdir "$root"/{original,next,upper,work}
cleanup() {
    if mountpoint -q "$root/next"; then umount "$root/next"; fi
    if mountpoint -q "$root/original"; then umount "$root/original"; fi
    rm -rf -- "$root"
}
trap cleanup EXIT
mount -o ro,loop -t erofs "$image" "$root/original"
mount -t overlay overlay -o "lowerdir=$root/original,upperdir=$root/upper,workdir=$root/work" "$root/next"
test -f "$root/next/etc/fstab.qcom" && test ! -L "$root/next/etc/fstab.qcom"
python3 -B - "$root" <<'PY'
from pathlib import Path
import os
import stat
import sys

root = Path(sys.argv[1])
src = root / "original/etc/fstab.qcom"
out = root / "next/etc/fstab.qcom"
data = src.read_bytes()
before = src.stat()
attrs = {key: os.getxattr(src, key) for key in sorted(os.listxattr(src))}
with out.open("r+b") as writer:
    assert writer.read() == data
    writer.seek(0)
    writer.write(data[:1])
after = out.stat()
assert (before.st_uid, before.st_gid, stat.S_IMODE(before.st_mode)) == (after.st_uid, after.st_gid, stat.S_IMODE(after.st_mode))
assert {key: os.getxattr(out, key) for key in sorted(os.listxattr(out))} == attrs
assert out.read_bytes() == data
assert src.read_bytes() == data
print("EROFS lower + ext4 upper copy-up preserved ownership, mode, bytes and xattrs")
print("xattrs:", ", ".join(attrs) or "(none)")
PY
