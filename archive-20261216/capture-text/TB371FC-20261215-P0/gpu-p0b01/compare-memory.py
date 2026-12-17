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
key='etc/init/init.tb371fc.memory.rc'
diff=[x for x in sorted(set(l)|set(r)) if l.get(x)!=r.get(x)]
print('entries',len(l),len(r),'delta',len(diff),diff[:8])
if diff!=[key] or l[key][:-1]!=r[key][:-1]:raise ValueError('metadata or payload mismatch')
expected=(old/key).read_text().splitlines()
actual=[x for x in (new/key).read_text().splitlines() if not x.strip().startswith('# MSM GEM')]
newcmd='    write /sys/kernel/mm/transparent_hugepage/shmem_enabled within_size'
if actual.count(newcmd)!=1:raise ValueError(key)
actual.remove(newcmd)
if actual!=expected:raise ValueError('other commands changed')
from collections import Counter
stats=Counter()
for p,d in r.items():
 if not stat.S_ISREG(d[0]) or not p.startswith(('lib64/','bin/')):continue
 with (new/p).open('rb') as f:
  if f.read(4)!=b'\x7fELF':continue
  f.seek(0)
  e=ELFFile(f)
  if e.elfclass!=64 or e['e_machine']!='EM_AARCH64':raise ValueError(p)
  a=min(s['p_align'] for s in e.iter_segments() if s['p_type']=='PT_LOAD')
  stats[a]+=1
print('all ELF identical',stats)
