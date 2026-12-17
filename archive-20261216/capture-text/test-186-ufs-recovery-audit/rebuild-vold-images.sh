#!/bin/bash
set -euo pipefail
dst=/mnt/d/capture/test-186-ufs-recovery-audit
src=/mnt/d/capture/test-182-ack-ufs-payloads/images
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
cd "$src"
grep -E ' (system|vendor)\.img$' SHA256SUMS | sha256sum -c
work=$(mktemp -d /var/tmp/tb371fc-vold-images.XXXXXX)
cleanup() {
    for tree in vendor system; do
        for layer in readback overlay original; do
            if mountpoint -q "$work/$tree/$layer"; then umount "$work/$tree/$layer"; fi
        done
    done
    rm -rf -- "$work"
}
trap cleanup EXIT
for tree in system vendor; do
    test ! -e "$dst/$tree.erofs"
    mkdir -p "$work/$tree"/{original,overlay,upper,work,readback}
    mount -o ro,loop -t erofs "$src/$tree.img" "$work/$tree/original"
    python3 -B - "$work/$tree" <<'PY'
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
    lo="$work/$tree/original"
    up="$work/$tree/upper"
    wo="$work/$tree/work"
    mount -t overlay overlay -o "lowerdir=$lo,upperdir=$up,workdir=$wo" "$work/$tree/overlay"
done
bash "$repo/tools/ack-workflow/set-ufs-vold-mount.sh" "$work/system/overlay" "$work/vendor/overlay"

for tree in system vendor; do
    printf 'Rebuilding %s from its overlay\n' "$tree"
    point="/$tree"
    if [[ $tree == system ]]; then point=/; fi
    mkfs.erofs --quiet --preserve-mtime -zlz4 --mount-point="$point" \
        "$dst/$tree.erofs" "$work/$tree/overlay"
    mount -o ro,loop -t erofs "$dst/$tree.erofs" "$work/$tree/readback"
done
python3 -B "$dst/check-vold-images.py" "$work" | tee "$dst/erofs-readback.txt"
cp "$work/vendor/readback/etc/fstab.qcom" "$dst/native-fstab.qcom"
cp "$work/system/readback/system/etc/init/init.tb371fc-native.rc" "$dst/init.tb371fc-native.rc"
(cd "$dst"; sha256sum system.erofs vendor.erofs native-fstab.qcom init.tb371fc-native.rc > erofs-before-avb.sha256)
