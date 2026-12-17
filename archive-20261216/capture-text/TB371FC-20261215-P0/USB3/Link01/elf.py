import hashlib,os
from pathlib import Path
from elftools.elf.elffile import ELFFile
v=Path(os.environ['UG'])/'mounted'
rows=[]
for p in sorted(v.rglob('*')):
 if p.is_symlink() or not p.is_file(): continue
 with p.open('rb') as f:
  if f.read(4)!=b'\x7fELF':continue
  f.seek(0)
  elf=ELFFile(f)
  if elf['e_type'] not in ('ET_DYN','ET_EXEC'):continue
  a=min(s['p_align'] for s in elf.iter_segments() if s['p_type']=='PT_LOAD')
  rows.append([str(p.relative_to(v)),elf['e_machine'],str(a),hashlib.sha256(p.read_bytes()).hexdigest()])
Path('ug01-elf.tsv').write_text(''.join('\t'.join(row)+'\n' for row in rows))
print(len(rows))
print('\n'.join(r[0] for r in rows if int(r[2])<16384))
