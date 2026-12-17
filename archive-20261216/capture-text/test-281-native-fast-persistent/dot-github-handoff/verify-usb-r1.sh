#!/bin/bash
set -euo pipefail
w=/var/tmp/tb371fc-usbr1.XiC2KD
d=$(mktemp -d)
mkdir "$d"/{base,new,merged,vendor}
trap 'umount "$d/merged" "$d/new" "$d/base" "$d/vendor" 2>/dev/null || :' EXIT
mount -t erofs -o ro,loop "$w/old.erofs" "$d/base"
mount -t erofs -o ro,loop "$w/new.erofs" "$d/new"
mount -t erofs -o ro,loop /mnt/d/capture/test-186-ufs-recovery-audit/vendor.img "$d/vendor"
mount -t overlay -o "ro,lowerdir=$d/new:$d/vendor" overlay "$d/merged"
grep -nF 'import /vendor/etc/init/hw/init.target.rc' "$d/merged/etc/init/hw/init.qcom.rc"
cmp "$d/new/etc/init/hw/init.target.rc" "$d/merged/etc/init/hw/init.target.rc"
grep -n -E 'setprop (vendor|sys)\.usb\.controller' "$d/merged/etc/init/hw/init.target.rc"
diff -qr "$d/base" "$d/new" > "$d/tree" || [[ $? == 1 ]]
cat "$d/tree"; [[ $(wc -l < "$d/tree") = 1 ]]; grep -q 'Only in .*: init$' "$d/tree"
dump.erofs -s "$w/new.erofs" | grep -i 'uuid' || :
python3 - "$w" <<'PY'
import gzip,sys
from pathlib import Path
d=Path(sys.argv[1])
def parse(path):
 b=gzip.decompress(path.read_bytes())
 obj={}; p=0
 while b[p:p+6]==b"070701":
  size=int(b[p+54:p+62],16); n=int(b[p+94:p+102],16)
  key=b[p+110:p+110+n-1].decode("ascii")
  if key=="TRAILER!!!": return obj
  q=(p+110+n+3)&~3
  metadata=tuple(int(b[p+i:p+i+8],16) for i in (14,22,30,38,46,62,70,78,86))
  assert key not in obj;obj[key]=(metadata,b[q:q+size])
  p=(q+size+3)&~3
 raise ValueError("not a complete newc archive")
a,b=map(parse,(d/"old.gz",d/"new.gz"))
assert a.keys()==b.keys()
diff=[k for k in a if a[k]!=b[k]]
assert diff==["bin/vendor-overlay.erofs"],diff
print(len(a),"ramdisk paths; only bin/vendor-overlay.erofs differs")
PY

