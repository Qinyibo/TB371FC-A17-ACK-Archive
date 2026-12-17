from pathlib import Path
import shutil,os,sys,stat,hashlib,collections,subprocess as sp
from elftools.elf.elffile import ELFFile
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def inv(root):
 out={}
 for p in [root,*root.rglob('*')]:
  s=p.lstat()
  x={k:os.getxattr(p,k,follow_symlinks=False) for k in os.listxattr(p,follow_symlinks=False)}
  content=digest(p) if stat.S_ISREG(s.st_mode) else os.readlink(p) if stat.S_ISLNK(s.st_mode) else None
  out[str(p.relative_to(root))]=(s.st_mode,s.st_uid,s.st_gid,x,content)
 return out
old=Path('old');new=Path('mounted')
a,b=inv(old),inv(new)
dif={k for k in a.keys()|b.keys() if a.get(k)!=b.get(k)}
print('delta',sorted(dif)[:12],len(dif))
exe='bin/hw/android.hardware.power-service.tb371fc'
assert dif=={exe,'build.prop','etc/powerhint.json','etc/init/power.tb371fc.rc','etc/init/hw/init.tb371fc.rc','etc/init/hwc3-drm.rc','etc/task_profiles.json'}
for k in a:assert a[k][:-1]==b[k][:-1],(k,a[k],b[k])
def needed(ef):return [t.needed for t in ef.get_section_by_name('.dynamic').iter_tags('DT_NEEDED')]
c=collections.Counter()
with open('elf.tsv','w') as log:
 for k,(mode,uid,gid,x,sha) in b.items():
  if not stat.S_ISREG(mode):continue
  with (new/k).open('rb') as f:
   if f.read(4)!=b'\x7fELF':continue
   f.seek(0);e=ELFFile(f)
   if k.startswith('firmware/') and e['e_type']=='ET_EXEC' or e['e_machine'] in ('EM_QDSP6','EM_BPF'):
    assert a[k]==b[k];continue
   assert e['e_machine']=='EM_AARCH64' and e.elfclass==64,k
   if e['e_type']=='ET_REL':assert k.endswith('.ko');continue
   loads=[s for s in e.iter_segments() if s['p_type']=='PT_LOAD']
   m=min(s['p_align'] for s in loads)
   assert all((s['p_vaddr']-s['p_offset'])%s['p_align']==0 for s in loads)
   assert m>=16384 or (m==4096 and a[k]==b[k])
   c[m]+=1;print(k,m,sha,sep='\t',file=log)
   if k==exe:
    with (old/k).open('rb') as f2:assert needed(e)==needed(ELFFile(f2))
    print('HAL DT_NEEDED unchanged',needed(e))
assert c[4096]==26
print(c)
