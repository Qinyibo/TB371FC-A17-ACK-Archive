set -euo pipefail
base="$1"
exe="$2"
out="$3"
test ! -e "$out"
echo "f0aa7f96c915b6d01731d05f4722cba157a06dbbb1970550b9fb24b7b1886c76  $base" | sha256sum -c
echo "0c3d9e07cc5f00bc67098644c282b262af02fe8f5c516236d352cabe53a29748  $exe" | sha256sum -c
w=$(mktemp -d /var/tmp/tb371-vendor-audio64.XXXXXX)
mkdir "$w/orig" "$w/tree" "$w/check"
cat > "$w/snapshot.py" <<'PY2'
import hashlib,json,os,stat,sys
from pathlib import Path
root=Path(sys.argv[1])
r={}
for parent,dirs,files in os.walk(root,followlinks=False):
 for k in [*dirs,*files]:
  p=Path(parent,k); s=p.lstat()
  v=[s.st_mode,s.st_uid,s.st_gid]
  x={n:os.getxattr(p,n,follow_symlinks=False).hex() for n in os.listxattr(p,follow_symlinks=False)}
  v.append(x)
  if stat.S_ISLNK(s.st_mode):v.append(os.readlink(p))
  elif stat.S_ISREG(s.st_mode):
   with p.open('rb') as f:v.append(hashlib.file_digest(f,'sha256').hexdigest())
  elif not stat.S_ISDIR(s.st_mode):v.append(s.st_rdev)
  r[str(p.relative_to(root))]=v
Path(sys.argv[2]).write_text(json.dumps(r,sort_keys=True))
PY2
unshare --mount --propagation private bash -s -- "$w" "$base" "$exe" <<'BUILD'
set -euo pipefail
w=$1;base=$2;exe=$3
mount -t erofs -o loop,ro "$base" "$w/orig"
cp -a "$w/orig/." "$w/tree/"
python3 "$w/snapshot.py" "$w/orig" "$w/orig.json"
python3 "$w/snapshot.py" "$w/tree" "$w/copied.json"
cmp "$w/orig.json" "$w/copied.json"
echo original_metadata_verified
t=bin/hw/android.hardware.audio.service
echo "54959448a1fb708574a037024a981bee739c60c202a3fc0d3309dd59e2f2879b  $w/tree/$t" | sha256sum -c
cat "$exe" > "$w/tree/$t"
mkfs.erofs -zlz4hc "$w/candidate.img" "$w/tree" > "$w/mkfs.log" 2>&1
fsck.erofs "$w/candidate.img"
mount -t erofs -o loop,ro "$w/candidate.img" "$w/check"
python3 "$w/snapshot.py" "$w/check" "$w/check.json"
python3 - "$w/orig.json" "$w/check.json" <<'PY2'
import json,sys
a,b=(json.load(open(p)) for p in sys.argv[1:])
assert a.keys()==b.keys()
changed=[k for k,v in a.items() if b[k]!=v]
assert changed==['bin/hw/android.hardware.audio.service'],changed[:60]
assert a[changed[0]][:-1]==b[changed[0]][:-1]
assert b[changed[0]][-1]=='0c3d9e07cc5f00bc67098644c282b262af02fe8f5c516236d352cabe53a29748'
print('verified vendor files, metadata and xattrs:',len(a),'only service content changed')
PY2
BUILD
bytes=$(stat -c %s "$w/candidate.img")
test "$bytes" -le 899739648
cp -n "$w/candidate.img" "$out"
cmp "$w/candidate.img" "$out"
sha256sum "$out"
echo "CANDIDATE_BYTES $bytes"
