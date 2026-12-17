#!/bin/bash
set -euo pipefail
SRC=/mnt/aosp17/tb371fc-p0-clock-1215/night-1216-0237/pno/pno02
MKFS=/mnt/aosp17/aosp17-qpr2-work/out/host/linux-x86/bin/mkfs.erofs
OUT=/mnt/aosp17/tb371fc-p0-clock-1215/night-1216-0237/test-ext-orig.img
cd "$SRC"
"$MKFS" -T1796963693 -U37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 \
  -Eforce-inode-extended \
  --mount-point=/vendor --fs-config-file=fsconfig "$OUT" vendor > "${OUT}.log"
ls -l "$OUT" "$SRC/vendor-pno01.img"
sha256sum "$OUT" "$SRC/vendor-pno01.img"
tail -8 "${OUT}.log"
