#!/usr/bin/env bash
# Usage: script source.c original.img new_output_dir gcc [compiler search paths...]
set -euo pipefail
test "$#" -ge 4
here=$(dirname "$(realpath "$0")")
src=$(realpath "$1")
base=$(realpath "$2")
mkdir "$3"
cd "$3"
shift 3
echo "4b6bfc33fe5464373bafad1f7d53c133e7b6f64140216f85774ea2ac50cd934b  $base" | sha256sum -c -
tr -d '\r' < "$src" > base.c
echo '1dbe9ef3e7777bc767a118188719ea1e48be276562ddf5c5ffa0aef8ebc1ae77  base.c' | sha256sum -c -
cc=("$@" -static -O2 -Wall -Wextra -Werror -DTB371FC_RETURN_AT=420)
mkdir ref
cp base.c ref/android-guard.c
"${cc[@]}" ref/android-guard.c -o old
patch --fuzz=0 -o android-guard.c base.c < "$here/0001-a17-qti-gpt-parent.patch"
"${cc[@]}" android-guard.c -o guard
sha256sum old guard
unpack_bootimg --boot_img "$base" --out orig --format=mkbootimg > args
mkdir before rd verify-rd
(cd before; gzip -dc ../orig/ramdisk | cpio --quiet -idm --no-absolute-filenames)
target=bin/tb371fc-android-guard
cmp old "before/$target"
cp -a before/. rd/
cat guard > "rd/$target"
# Restore each member mtime from the original newc archive.
python3 - <<'PY'
import gzip,os,stat
from pathlib import Path
with gzip.open('orig/ramdisk','rb') as stream:
    while True:
        header=stream.read(110)
        assert header[:6]==b'070701'
        fields=[int(header[i:i+8],16) for i in range(6,110,8)]
        mtime,size,namesize=fields[5],fields[6],fields[11]
        name=stream.read(namesize)[:-1].decode()
        if name=='TRAILER!!!':
            break
        assert not name.startswith('/') and '..' not in Path(name).parts
        os.utime(Path('rd')/name,(mtime,mtime),follow_symlinks=False)
        stream.seek((-(110+namesize))%4+size+(-size)%4,1)
PY
(cd rd; find . -print0 | LC_ALL=C sort -z | cpio --null --quiet -o -H newc --reproducible | gzip -n -9 > ../ramdisk)
python3 - <<'PY'
from pathlib import Path
import shlex,subprocess
args=shlex.split(Path("args").read_text())
assert args[args.index('--header_version')+1]=='2'
args[args.index('--ramdisk')+1]='ramdisk'
subprocess.run(['mkbootimg',*args,'-o','boot-a17-qti-gpt.img'],check=True)
PY
unpack_bootimg --boot_img boot-a17-qti-gpt.img --out verify --format=mkbootimg > check.args
sed 's@verify/@orig/@g' check.args |cmp - args
cmp verify/kernel orig/kernel
cmp verify/dtb orig/dtb
cmp verify/ramdisk ramdisk
(cd verify-rd;gzip -dc ../verify/ramdisk | cpio --quiet -idm --no-absolute-filenames)
python3 - guard <<'PY'
from pathlib import Path
import stat,sys,hashlib
def tree(base):
    result={}
    for p in Path(base).rglob('*'):
        s=p.lstat()
        name=str(p.relative_to(base))
        value=None
        if stat.S_ISREG(s.st_mode):
            value=hashlib.sha256(p.read_bytes()).hexdigest()
        elif stat.S_ISLNK(s.st_mode):
            value=str(p.readlink())
        result[name]=(s.st_mode,s.st_uid,s.st_gid,s.st_rdev,value)
    return result
orig=tree('before')
test=tree('verify-rd')
key='bin/tb371fc-android-guard'
assert orig.keys()==test.keys()
assert [k for k,v in orig.items() if v!=test[k]]==[key]
assert test[key][:-1]==orig[key][:-1]
assert test[key][-1]==hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest()
print(len(test),'entries: only the GPT guard content changed')
PY
test "$(stat -c %s boot-a17-qti-gpt.img)" -le 100663296
stat -c '%s bytes' boot-a17-qti-gpt.img
sha256sum boot-a17-qti-gpt.img
