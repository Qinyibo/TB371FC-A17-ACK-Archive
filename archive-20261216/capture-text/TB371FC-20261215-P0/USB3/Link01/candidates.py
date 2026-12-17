import csv,hashlib,os
from pathlib import Path
from elftools.elf.elffile import ELFFile
b=Path(os.environ['B'])
vendor=b.parents[2]/'vendor/lenovo/tb371fc'
bp=(vendor/'Android.bp').read_text()
pinned=dict(v.split('|') for v in (b/'proprietary-files.txt').read_text().splitlines() if v.startswith('vendor/'))
exceptions=[]
for block in bp.split('\n}'):
 if 'ignore_max_page_size: true' in block:
  paths=[p for p in pinned if 'proprietary/'+p[7:]+'"' in block]
  assert len(paths)==1,(paths,block[:100])
  exceptions+=paths
roots=[Path(os.environ['UG'])/'mounted', Path(os.environ['SD2'])/'mounted',Path(os.environ['A'])/'out/target/product/tb371fc/vendor']
roots+=[Path('/mnt/aosp17')/n for n in ['rc6-vendor-extract','rc6vendor','vendor_src','vendor_new','vendor_v2_chk']]
roots+=list(Path('/mnt/aosp17').glob('tb371fc-native*/mounted'))
groups={}
for p,h in pinned.items():
 if not p.startswith(('vendor/bin/','vendor/lib64/')):continue
 seen={}
 for root in roots:
  f=root/p[7:]
  if not f.is_file() or f.is_symlink():continue
  s=hashlib.sha256(f.read_bytes()).hexdigest()
  if s in seen:continue
  with f.open('rb') as i:
   if i.read(4)!=b'\x7fELF':continue
   i.seek(0);elf=ELFFile(i)
   if elf['e_machine']!='EM_AARCH64':continue
   seen[s]=min(a['p_align'] for a in elf.iter_segments() if a['p_type']=='PT_LOAD')
 if seen.get(h)==4096 and p not in exceptions:
  print(p,'unique',len(seen),'16k',sum(v>=16384 for v in seen.values()))
  groups[p]=seen
print('exceptions',len(exceptions),'unresolved',len(groups))
