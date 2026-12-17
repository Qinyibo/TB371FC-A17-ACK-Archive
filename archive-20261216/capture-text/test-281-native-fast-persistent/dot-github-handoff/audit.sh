#!/bin/bash
set -euo pipefail
p=$(mktemp -d)
out=/mnt/d/capture/test-281-native-fast-persistent
cpio_in=/var/tmp/tb371fc-fast-persistent.cVEs1j/ramdisk.gz
python3 - "$out/test-281-native-fast-persistent.img" "$cpio_in" <<'PY'
import hashlib, struct, sys
from pathlib import Path
b,p=map(Path,sys.argv[1:])
b=b.read_bytes()
off=4096+((struct.unpack_from("<I",b,8)[0]+4095)&~4095)
r=b[off:off+struct.unpack_from("<I",b,16)[0]]
assert r==p.read_bytes()
print("Exact 281 ramdisk SHA256",hashlib.sha256(r).hexdigest())
PY
cd "$p"
gzip -dc "$cpio_in" | cpio --quiet -id --no-absolute-filenames init android-init 'bin/vendor-overlay.erofs' '*metadata.img' '*misc.img' '*key*' '*auth*' 'tb371fc-image-list'
find . -type f -printf '%p %s\n'
fsck.erofs --extract="$p/vendor" "$p/bin/vendor-overlay.erofs"
find "$p/vendor" -type f | wc -l
find "$p/vendor" -type f | grep -Ei '(adb.?key|/ssh/|\.pem$|\.pk8$|\.p12$|/data/|/metadata/|credent|token|secret|account|private)' || :
grep -rlaE -m1 -- '-----BEGIN ([A-Z]+ )*PRIVATE KEY-----|github_pat_[a-zA-Z0-9_]{30,}|ya29\.[a-zA-Z0-9_-]{40,}' "$p/vendor" "$p/init" "$p/android-init" || :
for f in *metadata.img *misc.img; do
sha256sum "$f"; file "$f"
if file "$f" | grep -q 'ext[234] filesystem'; then debugfs -R 'ls -p /' "$f" 2>/dev/null; fi
done
cat tb371fc-image-list
sha256sum /var/tmp/tb371fc-fast-persistent.cVEs1j/fast/kernel /var/tmp/tb371fc-fast-persistent.cVEs1j/fast/dtb /var/tmp/tb371fc-222-fbe-quota.kgMWlt/usr/gen_init_cpio
printf 'audit scratch: %s\n' "$p"

