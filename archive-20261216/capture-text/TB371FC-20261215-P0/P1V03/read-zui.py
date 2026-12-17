import os,subprocess as sp,struct,hashlib
from pathlib import Path
z=Path(os.environ['ZUI'],'dtbo_a.img').read_bytes()
magic,total,header,entry,count,off,page,ver=struct.unpack_from('>8I',z)
assert magic==0xd7b7ab1e and total<=len(z) and count*entry+off<=total
print('SHA256',hashlib.sha256(z).hexdigest(),count,'entries')
for i in range(count):
 n,p,idx,rev=struct.unpack_from('>4I',z,off+i*entry)
 assert p+n<=total and z[p:p+4]==b'\xd0\x0d\xfe\xed'
 if b'nt36532' not in z[p:p+n]:continue
 f=Path(os.environ['ZD'],str(i)+'.dtbo')
 f.write_bytes(z[p:p+n])
 lines=sp.check_output(['dtc','-q','-q','-q','-I','dtb','-O','dts',str(f)],text=True).splitlines()
 print('index',i,'offset',p,'size',n,hex(idx),hex(rev))
 for j,line in enumerate(lines):
  if 'nt36532' in line and line.strip().endswith('{'):
   print(line.strip())
   for l in lines[j+1:]:
    if l==line[:len(line)-len(line.lstrip())]+'};':break
    if any(x in l for x in ('-hdr-','-peak-bright','-blackness','-dsi-bpp','-bit-per-pixel','-bit-per-component','bits-per-component','-panel-name','-hdr-enabled')):
     print(l.strip(),[int(v,16) for v in l.split('<')[-1].split('>')[0].split() if v.startswith('0x')])
