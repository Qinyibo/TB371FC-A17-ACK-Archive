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
pins=Path(os.environ["B"])/"migration/first-stage/firmware.sha256"
expect={p[4:]:h for h,p in map(str.split,pins.read_text().splitlines()) if p.startswith("lib/firmware/qcom/tb371fc/venus.")}
assert len(expect)==11
assert set(r)-set(l)==set(expect)|{'firmware/qcom/tb371fc'}
assert all(r[p]==l[p] for p in l)
for p,h in expect.items():
 mode,uid,gid,attrs,actual=r[p]
 assert digest(new/p)==actual==h and (stat.S_IMODE(mode),uid,gid)==(0o644,0,0)
 assert attrs['security.selinux'].rstrip(b'\0')==b'u:object_r:vendor_firmware_file:s0'
print(len(l),'unchanged',len(expect),'pinned files + directory',len(r),'entries')
