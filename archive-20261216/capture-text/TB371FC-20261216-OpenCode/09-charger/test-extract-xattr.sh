#!/bin/bash
set -euo pipefail
FSCK=/mnt/aosp17/aosp17-qpr2-work/out/host/linux-x86/bin/fsck.erofs
D=/mnt/aosp17/tb371fc-p0-clock-1215/night-1216-0237/extract-test-open1216
rm -rf "$D"
mkdir -p "$D"
"$FSCK" --extract="$D" --xattrs /mnt/aosp17/tb371fc-p0-clock-1215/night-1216-0237/pno/pno02/vendor-pno01.img
python3 - <<'PY'
import os
p='/mnt/aosp17/tb371fc-p0-clock-1215/night-1216-0237/extract-test-open1216'
print(repr(os.getxattr(p,'security.selinux',follow_symlinks=False)))
PY
