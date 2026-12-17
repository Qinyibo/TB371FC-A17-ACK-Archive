from pathlib import Path
import hashlib,os,re,subprocess,shutil
from elftools.elf.elffile import ELFFile
out=Path(os.environ['VCENC'])
base=Path(os.environ['UG'])/'mounted/lib64'
def symbols(p):
 with p.open('rb') as f:
  e=ELFFile(f)
  assert e['e_machine']=='EM_AARCH64' and e.elfclass==64 and all(i['p_align']>=16384 for i in e.iter_segments('PT_LOAD'))
  d=e.get_section_by_name('.dynamic')
  deps={t.needed for t in d.iter_tags('DT_NEEDED')}
  assert not list(d.iter_tags('DT_RUNPATH')) and not list(d.iter_tags('DT_RPATH'))
  sym=e.get_section_by_name('.dynsym')
  undef={i.name for i in sym.iter_symbols() if i['st_shndx']=='SHN_UNDEF' and i['st_info']['bind']=='STB_GLOBAL'}
  return deps,undef
for path in Path('candidate-out').glob('*.so'):
 a,b=symbols(base/path.name);c,d=symbols(path)
 print(path.name,'new dependencies',c-a,'new strong imports',d-b,'removed',b-d)
 assert not c-a
for h in [1080,2160]:
 for tag,run,n in [(f'v01-{h}','',30),(f'stream-02-native-{h}','-after-recovery',12)]:
  x=(out/(tag+'.sha256')).read_text().splitlines()
  assert len(x)==n and x==(out/(tag+run+'.c2.sha256')).read_text().splitlines()
  print(tag,len(x),'matched')
 assert (out/f'controls/control-{h}.hevc').read_bytes()==(out/f'v01-{h}.hevc').read_bytes()
assert (out/'v01-1080-recovered.c2.sha256').read_text()==(out/'v01-1080.sha256').read_text()
print('baseline recovered 30/30')
