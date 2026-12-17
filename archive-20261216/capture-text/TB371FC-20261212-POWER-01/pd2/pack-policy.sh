#!/usr/bin/env bash
set -euo pipefail
base=$(realpath "$1")
cil=$(realpath "$2")
audit=$(realpath "$3")
mkdir "$4"
cd "$4"
echo "bc0f77cae02a6833f24b3a67092a474c339c2d3dc5996024e9240cc747ef91b2  $base" | sha256sum -c -
mkdir -p orig/vendor out/vendor stage/vendor
mount -t erofs -o loop,ro "$base" orig/vendor
trap 'umount orig/vendor' EXIT
cp -a orig/vendor/. stage/vendor/
file=etc/selinux/vendor_sepolicy.cil
echo "faf80ff8638049c25f3db7f1230f0080cfd0c9d8630fc16f3cbde756ab8e0af2  orig/vendor/$file" | sha256sum -c -
cat "$cil" > "stage/vendor/$file"
python3 "$audit" stage/vendor
mkfs.erofs -zlz4hc -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -T 1230768000 --mount-point=/vendor vendor-pwr.img stage/vendor > mkfs.log
test "$(stat -c %s vendor-pwr.img)" -le 580661248
fsck.erofs vendor-pwr.img
mount -t erofs -o loop,ro vendor-pwr.img out/vendor
trap 'umount out/vendor; umount orig/vendor' EXIT
python3 "$audit" out/vendor
cmp "$cil" "out/vendor/$file"
python3 - "$file" <<'PY'
import hashlib,os,stat,sys
from pathlib import Path
def read_tree(p):
    root=Path(p)
    entries={}
    for f in [root,*root.rglob('*')]:
        st=f.lstat()
        attrs={k:os.getxattr(f,k,follow_symlinks=False) for k in os.listxattr(f,follow_symlinks=False)}
        val=None
        if stat.S_ISREG(st.st_mode):
            with f.open("rb") as stream:
                val=hashlib.file_digest(stream,"sha256").hexdigest()
        if f.is_symlink():val=os.readlink(f)
        entries[str(f.relative_to(root))]=(st.st_mode,st.st_uid,st.st_gid,st.st_rdev,attrs,val)
    return entries
old,new=map(read_tree,["orig/vendor","out/vendor"])
assert old.keys()==new.keys()
changes=[x for x in old if old[x]!=new[x]]
print(len(new),'entries, changed',len(changes),changes[:5])
key=sys.argv[1]
assert changes==[key]
assert old[key][:-1]==new[key][:-1]
print(new[key])
PY
stat -c '%s bytes' vendor-pwr.img
sha256sum vendor-pwr.img
