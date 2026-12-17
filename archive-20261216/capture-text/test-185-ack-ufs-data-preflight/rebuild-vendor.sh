#!/bin/bash
# Repack a candidate vendor without changing the formal 182 image or device state.
set -euo pipefail
test "$#" -eq 3
image=$(realpath -e -- "$1")
renderer=$(realpath -e -- "$2")
output=$(realpath -e -- "$3")
test ! -e "$output/vendor.erofs"
root=$(mktemp -d /var/tmp/tb371fc-vendor-candidate.XXXXXX)
mkdir "$root"/{original,next,upper,work,readback}
cleanup() {
    for name in readback next original; do
        if mountpoint -q "$root/$name"; then umount "$root/$name"; fi
    done
    rm -rf -- "$root"
}
trap cleanup EXIT
mount -o ro,loop -t erofs "$image" "$root/original"
python3 -B - "$root" <<'PY'
from pathlib import Path
import os
import stat
import sys

root = Path(sys.argv[1])
source, upper = root / "original", root / "upper"
info = source.stat()
os.chown(upper, info.st_uid, info.st_gid)
os.chmod(upper, stat.S_IMODE(info.st_mode))
for key in os.listxattr(source):
    os.setxattr(upper, key, os.getxattr(source, key))
os.utime(upper, ns=(info.st_atime_ns, info.st_mtime_ns))
PY
mount -t overlay overlay -o "lowerdir=$root/original,upperdir=$root/upper,workdir=$root/work" "$root/next"
test -f "$root/next/etc/fstab.qcom" && test ! -L "$root/next/etc/fstab.qcom"
cp "$root/original/etc/fstab.qcom" "$output/original.fstab.qcom"
python3 -B "$renderer" "$output/original.fstab.qcom" "$output/native.fstab.qcom"
# Copy up exactly this existing file in place so the original security context
# is preserved. The rest of the vendor is streamed from the read-only lower.
cat "$output/native.fstab.qcom" > "$root/next/etc/fstab.qcom"
touch -r "$root/original/etc/fstab.qcom" "$root/next/etc/fstab.qcom"
mkfs.erofs --quiet --preserve-mtime -zlz4hc,9 --mount-point=/vendor "$output/vendor.erofs" "$root/next"
mount -o ro,loop -t erofs "$output/vendor.erofs" "$root/readback"
cmp "$output/native.fstab.qcom" "$root/readback/etc/fstab.qcom"
python3 -B "$output/compare-vendor.py" "$root/original" "$root/readback"
(cd "$output"; sha256sum vendor.erofs original.fstab.qcom native.fstab.qcom > SHA256SUMS)
