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
test ! -e "$work/system/overlay/fstab.tb371fc"
cmp "$work/vendor/overlay/etc/fstab.qcom" "$work/vendor/overlay/etc/fstab.tb371fc"
test "$(stat -c %i "$work/vendor/overlay/etc/fstab.qcom")" = "$(stat -c %i "$work/vendor/overlay/etc/fstab.tb371fc")"
grep -F 'keydirectory=/metadata/vold/tb371fc/metadata_encryption' "$work/vendor/overlay/etc/fstab.tb371fc"
printf 'Current code verified against the original overlays\n'
