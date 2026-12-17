#!/bin/bash
set -euo pipefail
SRC=/mnt/aosp17/tb371fc-p0-clock-1215/night-1216-0237/pno/pno02
PNO=$SRC/vendor-pno01.img
HEALTH=/mnt/aosp17/aosp17-qpr2-work/system/core/healthd/images
OUT=/mnt/aosp17/tb371fc-p0-clock-1215/night-1216-0237/chg02-open-1216d
MKFS=/mnt/aosp17/aosp17-qpr2-work/out/host/linux-x86/bin/mkfs.erofs
FSCK=/mnt/aosp17/aosp17-qpr2-work/out/host/linux-x86/bin/fsck.erofs
VERIFY=/mnt/d/capture/TB371FC-20261216-OpenCode/09-charger/verify-inventory.py
if [ -e "$OUT" ]; then
  echo "refusing existing $OUT" >&2
  exit 1
fi
mkdir -p "$OUT"
cd "$OUT"
cp -a "$SRC/vendor" vendor
cp "$SRC/fsconfig" fsconfig

pack() {
  "$MKFS" -T 1796963693 -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 \
    -Eforce-inode-extended --mount-point=/vendor --fs-config-file=fsconfig "$1" vendor >"$1.log"
}

cleanup() {
  mountpoint -q "$OUT/mnt_base" && umount "$OUT/mnt_base" || true
  mountpoint -q "$OUT/mnt_ctl" && umount "$OUT/mnt_ctl" || true
  mountpoint -q "$OUT/mnt_cand" && umount "$OUT/mnt_cand" || true
}
trap cleanup EXIT

# Baseline gate: semantically identical to PNO01 before any addition.
if [ -e vendor/etc/res ]; then
  echo "unexpected vendor/etc/res in PNO01 source" >&2
  exit 1
fi
pack control.img
"$FSCK" control.img
mkdir -p mnt_base mnt_ctl
mount -t erofs -o loop,ro,nodev,nosuid,noexec "$PNO" mnt_base
mount -t erofs -o loop,ro,nodev,nosuid,noexec "$OUT/control.img" mnt_ctl
python3 "$VERIFY" same "$OUT/mnt_base" "$OUT/mnt_ctl"
umount mnt_ctl
umount mnt_base
sha256sum control.img "$PNO"
stat -c '%n %s' control.img "$PNO"

python3 - "$HEALTH" <<'PY'
import os, shutil, sys, hashlib
from pathlib import Path
health = Path(sys.argv[1])
root = Path('vendor')
dirs = [
    root / 'etc/res',
    root / 'etc/res/images',
    root / 'etc/res/images/default',
    root / 'etc/res/images/default/charger',
]
for d in dirs:
    if d.exists():
        raise SystemExit(f'existing {d}')
    d.mkdir()
    os.chown(d, 0, 2000)
    os.chmod(d, 0o755)
    os.setxattr(d, 'security.selinux', b'u:object_r:vendor_configs_file:s0')
    with open('fsconfig', 'a') as fs:
        print(f'{d} 0 2000 755', file=fs)

files = [
    ('battery_fail.png', 'a6adc7aaeee6bb1db8ad1dc3d6c2185b166fa106286092d300bfbb0aefae00a2'),
    ('battery_overheat.png', '32be74d87afd0215f08a48bbc1645d5ff6baa879726604b13123d115a6ab8328'),
    ('battery_scale.png', '7c95e165f9696d9aa61cf5abcb5cbbafd6a00e3ebb50ac20e1fbc533834a8cfe'),
]
for name, want in files:
    src = health / name
    got = hashlib.sha256(src.read_bytes()).hexdigest()
    if got != want:
        raise SystemExit(f'hash mismatch {name}: {got}')
    dst = dirs[-1] / name
    shutil.copyfile(src, dst)
    os.chown(dst, 0, 0)
    os.chmod(dst, 0o644)
    os.setxattr(dst, 'security.selinux', b'u:object_r:vendor_configs_file:s0')
    with open('fsconfig', 'a') as fs:
        print(f'{dst} 0 0 644', file=fs)
PY

pack vendor-chg02.img
pack repeat.img
cmp repeat.img vendor-chg02.img
"$FSCK" vendor-chg02.img
mkdir -p mnt_cand
mount -t erofs -o loop,ro,nodev,nosuid,noexec "$OUT/vendor-chg02.img" mnt_cand
mount -t erofs -o loop,ro,nodev,nosuid,noexec "$PNO" mnt_base
python3 "$VERIFY" add "$OUT/mnt_base" "$OUT/mnt_cand"
umount mnt_cand
umount mnt_base
sha256sum vendor-chg02.img repeat.img "$PNO"
stat -c '%n %s' vendor-chg02.img repeat.img "$PNO"
