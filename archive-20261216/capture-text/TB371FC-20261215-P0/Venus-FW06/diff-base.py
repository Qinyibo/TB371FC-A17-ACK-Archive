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
print(len(l),len(r),sum(l.get(k)!=r.get(k) for k in set(l)|set(r)))
for k in sorted(k for k in set(l)|set(r) if l.get(k)!=r.get(k))[:8]:
 print(k, [i for i in range(5) if l.get(k,[None]*5)[i]!=r.get(k,[None]*5)[i]])
