#!/bin/bash
set -euo pipefail
D=/mnt/aosp17/tb371fc-p0-clock-1215/night-1216-0237/mnt-test-open1216
mkdir -p "$D"
mount -t erofs -o loop,ro,nodev,nosuid,noexec /mnt/aosp17/tb371fc-p0-clock-1215/night-1216-0237/pno/pno02/vendor-pno01.img "$D"
ls "$D" | head
python3 - <<'PY'
import os
p='/mnt/aosp17/tb371fc-p0-clock-1215/night-1216-0237/mnt-test-open1216'
print(repr(os.getxattr(p,'security.selinux')))
PY
umount "$D"
