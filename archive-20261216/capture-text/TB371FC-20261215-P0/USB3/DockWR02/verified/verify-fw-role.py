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
k='bin/hw/android.hardware.usb-service.tb371fc'
assert l.keys()==r.keys() and len(l)==695
assert [v for v in l if l[v]!=r[v]]==[k]
assert l[k][:-1]==r[k][:-1]
assert r[k][-1]=='9f51da5dc36a653b4ab774df2747038a9ad51ce5cbdae1d5b6d3f173477114d6'
print(len(l),'entries; no unlabeled; mode uid gid xattrs unchanged; only delta',k)
