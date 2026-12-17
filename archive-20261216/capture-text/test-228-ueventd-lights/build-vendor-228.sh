#!/bin/bash
set -euo pipefail
dst=/mnt/d/capture/test-228-ueventd-lights
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
vendor=/mnt/d/capture/test-219-ack-fbe-scratch-data/vendor-219.img
work=$(mktemp -d /var/tmp/tb371fc-219.XXXXXX)
cd "$work"
for d in old upper overlay work readback unpack check; do mkdir "$d"; done
cleanup() {
    for d in readback overlay old; do
        if mountpoint -q "$work/$d"; then umount "$work/$d"; fi
    done
}
trap cleanup EXIT
printf '%s  %s\n' 8afa95f5afaa3590a79ba98cc16c0b0b863a926198c4906ab33e7f7079274d18 "$vendor" | sha256sum -c
mount -t erofs -o ro,loop "$vendor" old
python3 -B - <<'PY'
import os
import shutil
shutil.copystat("old", "upper")
os.chown("upper", os.stat("old").st_uid, os.stat("old").st_gid)
PY
mount -t overlay overlay -o "lowerdir=$work/old,upperdir=$work/upper,workdir=$work/work" overlay
rules=overlay/etc/ueventd.rc
fixture="$repo/tools/ack-workflow/ueventd.tb371fc-lights.rc"
test -f "$rules" && test ! -L "$rules"
test "$(grep -c '/sys/class/backlight/panel0-backlight' "$rules" || true)" = 0
old_size=$(stat -c %s "$rules")
printf '\n' >> "$rules"
cat "$fixture" >> "$rules"
touch -r old/etc/ueventd.rc "$rules"
cmp -n "$old_size" old/etc/ueventd.rc "$rules"
grep -Fx '/sys/class/backlight/panel0-backlight brightness 0664 root system' "$rules"
mkfs.erofs --quiet --preserve-mtime -zlz4 --mount-point=/vendor vendor-228.img overlay
mount -t erofs -o ro,loop vendor-228.img readback
python3 -B - <<'PY'
from pathlib import Path
from hashlib import file_digest
import os
import stat

def inventory(root):
    entries = {"": (root, os.lstat(root))}
    for parent, dirs, files in os.walk(root):
        for name in dirs + files:
            p = Path(parent) / name
            entries[str(p.relative_to(root))] = (p, os.lstat(p))
    return entries

old, new = inventory(Path("old")), inventory(Path("readback"))
assert old.keys() == new.keys()
differences = []
for name, (a, ainfo) in old.items():
    b, binfo = new[name]
    assert (ainfo.st_mode, ainfo.st_uid, ainfo.st_gid) == (binfo.st_mode,binfo.st_uid,binfo.st_gid), name
    attrs = sorted(os.listxattr(a, follow_symlinks=False))
    assert attrs == sorted(os.listxattr(b, follow_symlinks=False)), name
    assert all(os.getxattr(a,k,follow_symlinks=False) == os.getxattr(b,k,follow_symlinks=False) for k in attrs), name
    if stat.S_ISLNK(ainfo.st_mode):
        assert os.readlink(a) == os.readlink(b), name
    elif stat.S_ISREG(ainfo.st_mode):
        with a.open("rb") as astream, b.open("rb") as bstream:
            if file_digest(astream,"sha256").digest() != file_digest(bstream,"sha256").digest():
                differences.append(name)
    elif not stat.S_ISDIR(ainfo.st_mode):
        assert ainfo.st_rdev == binfo.st_rdev, name
assert sorted(differences) == ["etc/ueventd.rc"], differences
assert os.stat("readback/etc/fstab.qcom").st_ino == os.stat("readback/etc/fstab.tb371fc").st_ino
print(f"vendor inventory verified: {len(old)} entries; only {sorted(differences)} changed")
PY

test "$(stat -c %s vendor-228.img)" -le 899739648
install -m0644 vendor-228.img "$dst"
(cd "$dst"; sha256sum vendor-228.img > SHA256SUMS; sha256sum -c SHA256SUMS; cat SHA256SUMS)
