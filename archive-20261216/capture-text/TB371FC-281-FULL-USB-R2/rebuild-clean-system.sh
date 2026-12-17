#!/bin/bash
set -euo pipefail
base=/mnt/d/capture/test-186-ufs-recovery-audit
out=/mnt/d/capture/TB371FC-281-FULL-TEST
avb=/mnt/d/capture/test-180-ack-ufs-readonly/avbtool-a16.py
mkdir -p "$out"
scratch=$(mktemp -d /var/tmp/tb371fc-full.XXXXXX)
printf '%s\n' "$scratch" > "$out/work.txt"
mkdir "$scratch"/{source,merged,upper,work,check}
cleanup(){ for p in check merged source; do if mountpoint -q "$scratch/$p"; then umount "$scratch/$p"; fi; done; }
trap cleanup EXIT
df -h /var/tmp
mount -t erofs -o ro,loop "$base/system.img" "$scratch/source"
mount -t overlay -o "lowerdir=$scratch/source,upperdir=$scratch/upper,workdir=$scratch/work" overlay "$scratch/merged"
test -f "$scratch/merged/adb_keys"
rm -- "$scratch/merged/adb_keys"
test ! -e "$scratch/merged/adb_keys"
find "$scratch/merged" -iname 'adb_keys' -o -iname 'adbkey*' -o -iname '*authorized_keys*' | grep . && exit 1
test ! -e "$out/system.img"
mkfs.erofs --quiet --preserve-mtime -zlz4 --mount-point=/ "$out/system.img" "$scratch/merged"
mount -t erofs -o ro,loop "$out/system.img" "$scratch/check"
python3 - "$scratch" <<'PY'
import hashlib,os,stat,sys
from pathlib import Path
p=Path(sys.argv[1]); a,b=p/'source',p/'check'
def walk(root):
 return {os.path.relpath(os.path.join(d,n),root) for d,dd,ff in os.walk(root) for n in dd+ff}
left,right=walk(a),walk(b)
assert left-right=={'adb_keys'} and not right-left,(left-right,right-left)
check_count=0
for name in sorted(right):
 x,y=a/name,b/name
 sx,sy=x.lstat(),y.lstat()
 assert (sx.st_mode,sx.st_uid,sx.st_gid)==(sy.st_mode,sy.st_uid,sy.st_gid),name
 def xa(f):
  return {k:os.getxattr(f,k,follow_symlinks=False) for k in os.listxattr(f,follow_symlinks=False)}
 assert xa(x)==xa(y),name
 if x.is_symlink(): assert os.readlink(x)==os.readlink(y),name
 if stat.S_ISREG(sx.st_mode):
  assert sx.st_size==sy.st_size,name
  def hh(f):
   with open(f,'rb') as h: return hashlib.file_digest(h,'sha256').digest()
  assert hh(x)==hh(y),name
  check_count+=1
print(f"{len(right)} paths, {check_count} identical regular files, only /adb_keys removed",flush=True)
PY
umount "$scratch/check"
python3 -B "$avb" add_hashtree_footer --image "$out/system.img" --partition_name system --partition_size 9932111872 --hash_algorithm sha256 --do_not_generate_fec --do_not_append_vbmeta_image --output_vbmeta_image "$out/system-descriptor.img"
test -f "$base/vendor.img"
cp "$base/vendor.img" "$out/vendor.img"
printf '%s  %s\n' f0aa7f96c915b6d01731d05f4722cba157a06dbbb1970550b9fb24b7b1886c76 "$out/vendor.img" | sha256sum -c
sha256sum "$out/system.img" "$out/vendor.img"

