#!/bin/bash
set -euo pipefail
p=$(mktemp -d)
trap 'rm -rf -- "$p"' EXIT
python3 - "$p" "$@" <<'PY'
import gzip,hashlib,struct,sys
from pathlib import Path
for i,name in enumerate(sys.argv[2:]):
 b=Path(name).read_bytes(); rd=4096+((struct.unpack_from('<I',b,8)[0]+4095)&~4095)
 root=Path(sys.argv[1])/str(i)
 root.mkdir()
 disk=gzip.decompress(b[rd:rd+struct.unpack_from('<I',b,16)[0]])
 entries=[]; p=0
 while disk[p:p+6] in (b'070701', b'070702'):
  h=[int(disk[p+6+j:p+14+j],16) for j in range(0,104,8)]
  n=disk[p+110:p+110+h[11]-1].decode()
  start=(p+110+h[11]+3)&~3
  body=disk[start:start+h[6]]
  p=(start+h[6]+3)&~3
  if n=='TRAILER!!!': break
  entries.append(n)
  normalized=n.removeprefix('./')
  if normalized in ('tb371fc-test-metadata.img','tb371fc-test-misc.img','bin/vendor-overlay.erofs'):
   (root/Path(normalized).name).write_bytes(body)
  if any(s in body for s in (b'<REDACTED-KEY>', b'<REDACTED-KEY>', b'<REDACTED-KEY>', b'<REDACTED-KEY>')):
   raise SystemExit(f'private key marker in {n}')
 flagged=[s for s in entries if any(k in s.lower() for k in ('adbkey','private','authorized_keys','userdata','credential','/metadata/','/data/','/ssh/'))]
 print(Path(name).name, len(entries), 'entries; flagged:', flagged)
 if flagged: raise SystemExit('inspect flagged paths before publication')
 for wanted in ('tb371fc-test-metadata.img','tb371fc-test-misc.img','vendor-overlay.erofs'):
  if (root/wanted).is_file():
   print(wanted,hashlib.sha256((root/wanted).read_bytes()).hexdigest())
PY
for d in "$p"/*; do
 debugfs -R 'ls -p /' "$d/tb371fc-test-metadata.img" 2>/dev/null | tee "$d/meta.txt"
 test "$(grep -c '^/' "$d/meta.txt")" = 3
 grep -Fq '/lost+found/' "$d/meta.txt"
 cmp -n "$(stat -c %s "$d/tb371fc-test-misc.img")" "$d/tb371fc-test-misc.img" /dev/zero
 fsck.erofs --extract="$d/vendor" "$d/vendor-overlay.erofs"
 find "$d/vendor" -type f -printf '%P %s\n' | sort
 if grep -rlaqE -- '-----BEGIN ([A-Z]+ )*PRIVATE KEY-----|github_pat_[a-zA-Z0-9_]{30,}|ya29\.[a-zA-Z0-9_-]{40,}' "$d/vendor"; then exit 4; fi
done

