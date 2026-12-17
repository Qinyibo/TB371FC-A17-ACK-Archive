from pathlib import Path
import gzip, hashlib, struct, sys
assert len(sys.argv)==3, 'Usage: repack.py VERIFIED_BUS_ONLY_BOOT NEW_QCOM_MODULE'
base=Path(sys.argv[1]).read_bytes()
module=Path(sys.argv[2]).read_bytes()
assert hashlib.sha256(base).hexdigest()=='25f7643cc56090874aa4b55b79e96db6f38a5570bb0c17d2dd575f4a9bd80c18'
assert module[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<H',module,18)[0]==183
assert b'name=qcom_pmic_tcpm\0' in module and b'vermagic=6.18.65-tb371fc-android16-firststage ' in module
u=lambda i:struct.unpack_from('<I',base,i)[0]
pg=u(36); aligned=lambda n:(n+pg-1)//pg*pg
assert base[:8]==b'ANDROID!' and pg==4096 and u(40)==2 and u(24)==u(1632)==0
rs=pg+aligned(u(8)); ds=rs+aligned(u(16)); end=ds+aligned(u(1648))
kernel, rd, dt=base[pg:pg+u(8)],base[rs:rs+u(16)],base[ds:ds+u(1648)]
def buildid(r):
 h=hashlib.sha1()
 for p in (kernel,r,b'',b'',dt):
  h.update(p); h.update(struct.pack('<I',len(p)))
 return h.digest()
assert base[576:596]==buildid(rd) and not any(base[end:])
def scan(raw):
 i=0; entries={}
 while raw[i:i+6]==b'070701':
  size,namesz=(int(raw[i+a:i+a+8],16) for a in (54,94))
  p=i+110+namesz; p=(p+3)&~3
  nxt=(p+size+3)&~3
  name=raw[i+110:i+110+namesz-1].decode()
  if name=='TRAILER!!!':
   assert size==0 and not any(raw[nxt:])
   return entries, raw[i:]
  assert name not in entries and nxt<=len(raw)
  entries[name]=(raw[i:p],raw[p:p+size],raw[i:nxt])
  i=nxt
 raise ValueError('invalid CPIO')
before,tail=scan(gzip.decompress(rd))
target='bin/tb371fc-subsys/qcom_pmic_tcpm.ko'
h,d,_=before[target]
assert hashlib.sha256(d).hexdigest()=='4bf9587c7638465448a4891a064ea0e78f6810b085ef4a07563af15e78eb0015'
new=h[:54]+f'{len(module):08x}'.encode()+h[62:]+module+bytes((-len(module))%4)
all_data=b''.join(new if name==target else old[2] for name,old in before.items())+tail
after,t2=scan(all_data)
assert list(before)==list(after) and t2==tail
assert [n for n in before if before[n]!=after[n]]==[target] and after[target][1]==module
ramdisk=gzip.compress(all_data,compresslevel=9,mtime=0)
header=bytearray(base[:pg]);struct.pack_into('<I',header,16,len(ramdisk));header[576:596]=buildid(ramdisk)
image=bytes(header)+base[pg:rs]+ramdisk+bytes(aligned(len(ramdisk))-len(ramdisk))+base[ds:end]
assert len(image)<=len(base)
Path('boot_a-PD-RECOVERY-R2-NOT-FLASHED.img').write_bytes(image+bytes(len(base)-len(image)))
