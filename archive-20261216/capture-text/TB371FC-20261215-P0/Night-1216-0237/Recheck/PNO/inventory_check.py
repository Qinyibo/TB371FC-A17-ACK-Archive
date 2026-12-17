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
import sys
old,new,apk=map(Path,sys.argv[1:4])
a,b=inventory(old),inventory(new)
extra=sorted(set(b)-set(a)); missing=sorted(set(a)-set(b))
ref=a['overlay/TB371FCFramework.apk']; x=b.get('overlay/TB371FCWifi.apk'); sha=digest(apk)
ok=len(a)==695 and not missing and extra==['overlay/TB371FCWifi.apk'] and all(a[k]==b[k] for k in a)
ok=ok and x is not None and x[:4]==ref[:4] and x[4]==sha
print(len(a),len(b),extra,missing,sha)
sys.exit(0 if ok else 1)
