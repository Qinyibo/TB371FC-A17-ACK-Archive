#!/bin/bash
set -euo pipefail
base="$GD/ug03"
SOURCE_DATE_EPOCH=1796963693
pack() {
  "$H/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 --mount-point=/vendor --fs-config-file=fsconfig "$1" vendor >"$1.log"
}
if [ -e vendor ] || [ -e fsconfig ]; then exit 1; fi
cp -a "$base/vendor" vendor
cp "$base/fsconfig" fsconfig
pack control.img
cmp control.img "$base/vendor-ug03.img"
if [ -e vendor/overlay/TB371FCWifi.apk ]; then exit 1; fi
cp "$PNO/TB371FCWifi.apk" vendor/overlay/TB371FCWifi.apk
python3 - "$PNO/TB371FCWifi.apk" vendor/overlay/TB371FCFramework.apk vendor/overlay/TB371FCWifi.apk <<'PY'
import filecmp, os, sys
src, ref, dst = sys.argv[1:]
v = os.getxattr(ref, "security.selinux")
if v.replace(b"\0", b"") != b"u:object_r:vendor_overlay_file:s0":
    raise SystemExit("unexpected reference xattr: %r" % (v,))
os.setxattr(dst, "security.selinux", v)
if os.getxattr(dst, "security.selinux") != v:
    raise SystemExit("xattr mismatch")
if not filecmp.cmp(src, dst, shallow=False):
    raise SystemExit("content mismatch")
PY
if grep -qF "vendor/overlay/TB371FCWifi.apk " fsconfig; then exit 1; fi
printf '%s\n' "vendor/overlay/TB371FCWifi.apk 0 0 644" >>fsconfig
pack vendor-pno01.img
test "$(stat -c %s vendor-pno01.img)" -le 580661248
pack repeat.img
cmp repeat.img vendor-pno01.img
stat -c '%n %s' vendor-pno01.img repeat.img
sha256sum vendor-pno01.img repeat.img
