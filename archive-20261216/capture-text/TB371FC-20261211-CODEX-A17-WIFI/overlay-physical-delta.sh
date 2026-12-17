#!/usr/bin/env bash
set -euo pipefail
d=/mnt/d/capture/TB371FC-20261211-CODEX-A17-WIFI
base=/var/tmp/tb371fc-rc12-power.zQUa4W
w=$(mktemp -d /var/tmp/tb371fc-overlay-diff.XXXXXX)
mkdir "$w/vendor" "$w/postinstall"
gzip -dc "$base/ramdisk" | cpio -i --quiet --to-stdout bin/vendor-overlay.erofs > "$w/overlay.erofs"
mount -t erofs -o loop,ro "$d/vendor_a_RC19h-aidlwifi.img" "$w/vendor"
trap 'umount "$w/vendor"' EXIT
mount -t erofs -o loop,ro "$w/overlay.erofs" "$w/postinstall"
trap 'umount "$w/postinstall"; umount "$w/vendor"' EXIT
python3 - "$w" <<'PY' > "$d/overlay-physical-delta.tsv"
from pathlib import Path
import os, sys

base = Path(sys.argv[1])
v, o = base / "vendor", base / "postinstall"
for src in sorted(o.rglob("*")):
    rel = src.relative_to(o)
    dst = v / rel
    if src.is_symlink():
        if not dst.is_symlink() or os.readlink(src) != os.readlink(dst):
            print(f"symlink\t{rel}")
    elif src.is_file():
        if not dst.is_file() or dst.is_symlink():
            print(f"missing\t{src.stat().st_size}\t{rel}")
        elif src.read_bytes() != dst.read_bytes():
            print(f"different\t{src.stat().st_size}\t{rel}")
PY
cat "$d/overlay-physical-delta.tsv"