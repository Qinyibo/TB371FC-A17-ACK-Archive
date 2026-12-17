from pathlib import Path
from elftools.elf.elffile import ELFFile
import os, stat, hashlib, sys, collections
def digest(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def inventory(root):
    files={}
    for p in (root,*root.rglob('*')):
        s=p.lstat()
        ctx=os.getxattr(p,'security.selinux',follow_symlinks=False).rstrip(b'\0')
        if b'unlabeled' in ctx or not ctx: raise ValueError(p)
        attrs={k:os.getxattr(p,k,follow_symlinks=False) for k in os.listxattr(p,follow_symlinks=False)}
        data=digest(p) if stat.S_ISREG(s.st_mode) else os.readlink(p) if stat.S_ISLNK(s.st_mode) else None
        files[str(p.relative_to(root))]=(s.st_mode,s.st_uid,s.st_gid,attrs,data)
    return files
old,new=map(Path,sys.argv[1:])
l,r=inventory(old),inventory(new)
k='bin/hw/android.hardware.usb.gadget-service.tb371fc'
assert l.keys()==r.keys() and len(l)==695
assert [v for v in l if l[v]!=r[v]]==[k]
assert l[k][:-1]==r[k][:-1]
assert r[k][-1]=='e5017df0f5a2ab12729435fc27b3bda38a28db07af0412be679653b6fd2ba935'
print(len(l),'entries; no unlabeled; mode uid gid xattrs unchanged; only delta',k)
