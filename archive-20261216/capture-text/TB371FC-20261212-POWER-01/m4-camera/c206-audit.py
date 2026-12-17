from pathlib import Path
import subprocess as sp,sys,os,hashlib,stat
a,b,c=map(Path,sys.argv[1:])
def manifest(d):
    rows={}
    for f in d.rglob('*'):
        st=f.lstat()
        label=os.getxattr(f,'security.selinux',follow_symlinks=False).decode().strip('\0')
        h=hashlib.sha256(f.read_bytes()).hexdigest() if stat.S_ISREG(st.st_mode) else os.readlink(f) if stat.S_ISLNK(st.st_mode) else ''
        rows[str(f.relative_to(d))]=(st.st_mode,st.st_uid,st.st_gid,label,h)
    return rows
old,new=manifest(a),manifest(b)

ko={'lib/modules/'+line.split()[1] for line in (c/'modules.sha256').read_text().splitlines()}
added=new.keys()-old.keys()
removed=old.keys()-new.keys()
changed={k for k in old.keys()&new.keys() if old[k]!=new[k]}
rc='etc/init/tb371fc-camera.rc'
assert removed=={'lib/modules/MODULE-INFO.txt','lib/modules/SHA256SUMS'}
assert changed=={'lib/modules/s5k4h7.ko'}
assert added | changed == ko | {rc}
for k in sorted(ko | {rc}):
    print(k, new[k][:4])
    assert new[k][:4]==old['etc/init/tb371fc-boot-media.rc' if k==rc else 'lib/modules/s5k4h7.ko'][:4]
print('removed', sorted(removed), 'added',len(added),'changed',changed)
