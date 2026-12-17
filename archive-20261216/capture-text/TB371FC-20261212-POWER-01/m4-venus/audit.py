from pathlib import Path
import subprocess as sp,sys,os,hashlib,stat
a,b=map(Path,sys.argv[1:])
def manifest(d):
    rows={}
    for f in d.rglob('*'):
        st=f.lstat()
        label=os.getxattr(f,'security.selinux',follow_symlinks=False).decode().strip('\0')
        h=hashlib.sha256(f.read_bytes()).hexdigest() if stat.S_ISREG(st.st_mode) else os.readlink(f) if stat.S_ISLNK(st.st_mode) else ''
        rows[str(f.relative_to(d))]=(st.st_mode,st.st_uid,st.st_gid,label,h)
    return rows
old,new=manifest(a),manifest(b)
added=new.keys()-old.keys()
changed=[k for k in old if new.get(k)!=old[k]]
print('delta',len(added),changed)
assert changed==['etc/selinux/vendor_file_contexts'] and len(added)==71
for k in sorted(added):
    if k.startswith('lib64/codec2-venus'):
        assert new[k][3]=='u:object_r:vendor_file:s0'
    else: print(k,new[k][3])
assert not any(k.endswith('.ko') for k in added)
defs=set()
needs=set()
for f in [*Path("llndk").glob('*.so'),*Path('c2-pinned').glob('*.so'),Path("c2-pinned/android.hardware.media.c2-default-service")]:
    syms=sp.check_output(['llvm-readelf','--dyn-syms','--wide',f],text=True)
    for line in syms.splitlines():
        row=line.split()
        if len(row)<8 or row[4] not in ('WEAK','GLOBAL'): continue
        name=row[7].replace('@@','@')
        if row[6]=='UND':
            if row[4]=='GLOBAL' and f.parent.name=='c2-pinned':needs.add(name)
        else:
            defs.add(name)
            if '@@' in row[7]: defs.add(name.split('@')[0])
print('required',len(needs),'unresolved',len(needs-defs),sorted(needs-defs)[:9])
if needs-defs:sys.exit('ABI mismatch')
