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
left,right=inventory(old),inventory(new)
diff=[p for p in sorted(left.keys()|right.keys()) if left.get(p)!=right.get(p)]
print('entries',len(left),len(right),'delta',diff[:10],len(diff))
if diff!=['build.prop'] or left['build.prop'][:-1]!=right['build.prop'][:-1]:
    raise ValueError('Unexpected delta')
key=b'vendor.hwc.drm.scale_with_gpu=1\n'
raw=(new/'build.prop').read_bytes()
if raw.count(key)!=1 or raw.replace(key,b'')!=(old/'build.prop').read_bytes():
    raise ValueError('Unexpected prop')
print('Only new HWC property, other metadata and all ELFs identical')
