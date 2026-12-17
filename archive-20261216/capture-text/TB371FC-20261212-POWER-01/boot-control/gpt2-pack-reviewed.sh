#!/usr/bin/env bash
set -euo pipefail
test "$#" = 4
base=$(realpath "$1")
src=$(realpath "$2")
audit=$(realpath "$3")
mkdir "$4"
cd "$4"
check() {
  echo "$1  $2" | sha256sum -c -
}
check aca5fffa0a1d5e97d0a90dc466e70d5b0eb6b6dbdfa4b3df4a18a6d43196683d "$base"
check c34bea20e9225f6b4a83b8c421abffd1197c4fcca84a2d8aa6e268461b80477b "$src/tb371fc-aidl"
host_init_verifier "$src/bootctrl.rc"
assemble_vintf -i "$src/bootctrl.xml" -o assembled.xml
mkdir -p orig/vendor out/vendor stage/vendor
mount -t erofs -o loop,ro "$base" orig/vendor
trap 'umount orig/vendor' EXIT
check 017c26d0b43476e9391c9a756644243c133cbb2961192569791d46de0d12924f orig/vendor/lib64/libboot_control_qti.so
check d27c126c6fe62216abbef8623f7090e77179061dc9afaeeb1c47d6fb547e6b8d orig/vendor/lib64/librecovery_updater.so
cp -a orig/vendor/. stage/vendor/
cat > delta.py <<'PY'
from pathlib import Path
import os,sys,stat,hashlib
v=Path('stage/vendor')
src=Path(sys.argv[1])
svc='bin/hw/android.hardware.boot-service.tb371fc'
rc='etc/init/bootctrl.rc'
xml='etc/vintf/manifest/bootctrl.xml'
fc='etc/selinux/vendor_file_contexts'
impl='lib64/hw/android.hardware.boot@1.0-impl-1.1-qti.so'
targets={
 'bin/hw/android.hardware.boot@1.1-service':(svc,'tb371fc-aidl','hal_bootctl_default_exec'),
 'etc/init/android.hardware.boot@1.1-service.rc':(rc,'bootctrl.rc','vendor_configs_file'),
 'etc/vintf/manifest/android.hardware.boot@1.1.xml':(xml,'bootctrl.xml','vendor_configs_file')}
if sys.argv[2]=='stage':
    for old,(new,source,label) in targets.items():
        assert not (v/new).exists()
        (v/old).rename(v/new)
        (v/new).write_bytes((src/source).read_bytes())
    (v/impl).unlink()
    lines=(v/fc).read_bytes().splitlines(keepends=True)
    indices=[i for i,line in enumerate(lines) if b'hal_bootctl_default_exec' in line and b'boot@1' in line]
    assert len(indices)==1
    lines[indices[0]]=(src/'file_contexts').read_bytes()
    (v/fc).write_bytes(b''.join(lines))
    sys.exit(0)
def scan(root):
    result={}
    for f in [root,*root.rglob('*')]:
        s=f.lstat()
        attrs={k:os.getxattr(f,k,follow_symlinks=False) for k in os.listxattr(f,follow_symlinks=False)}
        val=None
        if stat.S_ISREG(s.st_mode):
            with f.open('rb') as stream:val=hashlib.file_digest(stream,'sha256').hexdigest()
        if f.is_symlink():val=os.readlink(f)
        result[str(f.relative_to(root))]=(s.st_mode,s.st_uid,s.st_gid,s.st_rdev,attrs,val)
    return result
a,b=map(scan,map(Path,['orig/vendor','out/vendor']))
assert a.keys()-b.keys()==set(targets)|{impl}
assert b.keys()-a.keys()=={svc,rc,xml}
assert {k for k in a.keys()&b.keys() if a[k]!=b[k]}=={fc}
assert a[fc][:-1]==b[fc][:-1]
for old,(new,source,label) in targets.items():
    assert a[old][:-1]==b[new][:-1]
    assert b[new][4]['security.selinux'].decode().rstrip(chr(0))=='u:object_r:'+label+':s0'
    assert b[new][-1]==hashlib.sha256((src/source).read_bytes()).hexdigest()
    print(new,b[new])
print('removed',sorted(a.keys()-b.keys()),'only changed',fc,'entries',len(b))
PY
python3 delta.py "$src" stage
python3 "$audit" stage/vendor
mkfs.erofs -zlz4hc -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -T 1230768000 --mount-point=/vendor vendor-bootctl.img stage/vendor > mkfs.log
test "$(stat -c %s vendor-bootctl.img)" -le 580661248
fsck.erofs vendor-bootctl.img
mount -t erofs -o loop,ro vendor-bootctl.img out/vendor
trap 'umount out/vendor; umount orig/vendor' EXIT
python3 "$audit" out/vendor
python3 delta.py "$src" verify
stat -c '%s bytes' vendor-bootctl.img
sha256sum vendor-bootctl.img
