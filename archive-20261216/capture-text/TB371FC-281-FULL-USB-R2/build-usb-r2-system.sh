#!/bin/bash
set -euo pipefail
src=/mnt/d/capture/TB371FC-281-FULL-TEST
out=/mnt/d/capture/TB371FC-281-FULL-USB-R2
avb=/mnt/d/capture/test-180-ack-ufs-readonly/avbtool-a16.py
mkdir -p "$out"
scratch=$(mktemp -d /var/tmp/tb371fc-usb-r2.XXXXXX)
mkdir "$scratch"/{source,merged,upper,work,check}
cleanup(){ for p in check merged source; do if mountpoint -q "$scratch/$p"; then umount "$scratch/$p"; fi; done; }
trap cleanup EXIT
mount -t erofs -o ro,loop "$src/system.img" "$scratch/source"
test ! -e "$scratch/source/adb_keys"
mount -t overlay -o "lowerdir=$scratch/source,upperdir=$scratch/upper,workdir=$scratch/work" overlay "$scratch/merged"
rc=system/etc/init/init.tb371fc-test-adb.rc
printf '%s  %s\n' 8b5c08dac8d65d38a1e3dd0cc3fea7250f6b338ba8d52c9442d631eb48a27342 "$scratch/source/$rc" | sha256sum -c
python3 -B - "$scratch/merged/$rc" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1]); b=p.read_bytes()
trigger=b"on property:sys.usb.ffs.ready=1 && property:ro.boot.tb371fc_usb_adb=1\n"
before=b"    write /config/usb_gadget/tb371fc-diag/UDC ${sys.usb.controller}\n"
after=b"    write /config/usb_gadget/tb371fc-diag/UDC a600000.usb\n"
assert b.count(trigger)==b.count(before)==1 and b.index(trigger)<b.index(before)
p.write_bytes(b.replace(before,after,1))
PY
touch -r "$scratch/source/$rc" "$scratch/merged/$rc"
test ! -e "$out/system.img"
mkfs.erofs --quiet --preserve-mtime -zlz4 --mount-point=/ "$out/system.img" "$scratch/merged"
mount -t erofs -o ro,loop "$out/system.img" "$scratch/check"
python3 - "$scratch" "$rc" <<'PY'
import hashlib,os,stat,sys
from pathlib import Path
p=Path(sys.argv[1]); a,b=p/'source',p/'check'; rc=sys.argv[2]
def paths(root):
 return {os.path.relpath(os.path.join(d,n),root) for d,ds,fs in os.walk(root) for n in ds+fs}
l,r=paths(a),paths(b)
assert l==r and 'adb_keys' not in r
changes=[]
for rel in sorted(r):
 x,y=a/rel,b/rel
 t,u=x.lstat(),y.lstat()
 assert (t.st_mode,t.st_uid,t.st_gid)==(u.st_mode,u.st_uid,u.st_gid),rel
 def xa(f): return {k:os.getxattr(f,k,follow_symlinks=False) for k in os.listxattr(f,follow_symlinks=False)}
 assert xa(x)==xa(y),rel
 if x.is_symlink(): assert os.readlink(x)==os.readlink(y),rel
 if stat.S_ISREG(t.st_mode):
  def h(f):
   with f.open('rb') as x: return hashlib.file_digest(x,'sha256').digest()
  if h(x)!=h(y): changes.append(rel)
assert changes==[rc],changes
old=(a/rc).read_bytes()
assert (b/rc).read_bytes()==old.replace(b'UDC ${sys.usb.controller}',b'UDC a600000.usb',1)
print(len(r),'paths, one rc content changed, no credentials added',flush=True)
PY
umount "$scratch/check"
python3 -B "$avb" add_hashtree_footer --image "$out/system.img" --partition_name system --partition_size 9932111872 --hash_algorithm sha256 --do_not_generate_fec --do_not_append_vbmeta_image --output_vbmeta_image "$out/system-descriptor.img"
sha256sum "$out/system.img"

