#!/usr/bin/env bash
# Offline only. Repack M1 with the tested gauge driver, leaving boot parameters intact.
set -euo pipefail
test "$#" = 3
base=$(realpath "$1")
module=$(realpath "$2")
mkdir "$3"
cd "$3"
sha256sum -c <<SUMS
cddf4165bd501327862d23cbb458721411e4389f71a7779a9b5e42f424394e81  $base
f6b51aac4799f107fffb02476724d76c264f90119836f5f292980c60e4620bad  $module
SUMS
unpack_bootimg --boot_img "$base" --out orig --format=mkbootimg > args
mkdir before rd verify-rd
(cd before; gzip -dc ../orig/ramdisk | cpio --quiet -idm --no-absolute-filenames)
echo '42916f1b8cceb1cfc358f4df831fab64c08b96af5d3fca23f9b99b17ada8213d  before/bin/mm8013.ko' | sha256sum -c -
cmp <(modinfo -F vermagic before/bin/mm8013.ko) <(modinfo -F vermagic "$module")
cp -a before/. rd/
install -m 0644 "$module" rd/bin/mm8013.ko
# Extraction creates directories and links with wall-clock timestamps.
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
subprocess.run(['mkbootimg',*args,'-o','boot-m1-mm8013.img'],check=True)
PY
unpack_bootimg --boot_img boot-m1-mm8013.img --out verify --format=mkbootimg > check.args
sed 's@verify/@orig/@g' check.args |cmp - args
cmp verify/kernel orig/kernel
cmp verify/dtb orig/dtb
cmp verify/ramdisk ramdisk
(cd verify-rd;gzip -dc ../verify/ramdisk | cpio --quiet -idm --no-absolute-filenames)
python3 - "$module" <<'PY'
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
key='bin/mm8013.ko'
assert orig.keys()==test.keys()
assert [k for k,v in orig.items() if v!=test[k]]==[key]
assert test[key][:-1]==orig[key][:-1]
assert test[key][-1]==hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest()
print(len(test),'entries: only the gauge module content changed')
PY
test "$(stat -c %s boot-m1-mm8013.img)" -le 100663296
stat -c '%s bytes' boot-m1-mm8013.img
sha256sum boot-m1-mm8013.img
