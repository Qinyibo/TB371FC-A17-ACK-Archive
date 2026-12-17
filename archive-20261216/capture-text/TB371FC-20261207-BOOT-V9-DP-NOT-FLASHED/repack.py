import gzip, hashlib, struct
from pathlib import Path
out=Path('boot-v9-dp-candidate')
base=Path('boot-v8-usb-audio/boot_a.img').read_bytes()
mods=Path('../NOT-FOR-FLASH-pack-v3/pm8150b-mods')
u=lambda n:struct.unpack_from('<I',base,n)[0]
pg=u(36); align=lambda n:(n+pg-1)//pg*pg
assert base[:8]==b'ANDROID!' and u(40)==2 and pg==4096 and u(24)==u(1632)==0
rs=pg+align(u(8)); ds=rs+align(u(16)); stop=ds+align(u(1648))
kernel=base[pg:pg+u(8)]; rd0=base[rs:rs+u(16)]; dt0=base[ds:ds+u(1648)]
def id_(rd,dt):
 h=hashlib.sha1()
 for p in (kernel,rd,b'',b'',dt):
  h.update(p);h.update(struct.pack('<I',len(p)))
 return h.digest()
assert not any(base[stop:]) and base[576:596]==id_(rd0,dt0)
def entries(data):
 i=0; result={}
 while data[i:i+6]==b'070701':
  fields=[int(data[j:j+8],16) for j in range(i+6,i+110,8)]
  end=i+110+fields[11]; name=data[i+110:end-1].decode(); start=(end+3)&~3; nxt=(start+fields[6]+3)&~3
  if name=='TRAILER!!!':
   assert not any(data[nxt:]);return result,data[i:]
  assert name not in result;result[name]=(fields,data[start:start+fields[6]],data[i:nxt]);i=nxt
 raise ValueError('Invalid cpio')
def make(name,fields,blob,ino=None):
 n=name.encode()+b'\0'; f=fields[:]; f[6]=len(blob);f[11]=len(n)
 if ino is not None:f[0]=ino;f[4]=1
 h=b'070701'+''.join(f'{x:08x}' for x in f).encode()+n
 return h+bytes((-len(h))%4)+blob+bytes((-len(blob))%4)
orig,tail=entries(gzip.decompress(rd0))
root='bin/tb371fc-subsys/'
load=root+'modules.load'; names=['aux-bridge.ko','phy-qcom-qmp-combo.ko','typec_displayport.ko','ps5169.ko']
lines=orig[load][1].decode().splitlines(); idx=lines.index('qcom_pmic_tcpm.ko')+1
assert not set(lines)&set(names)
newmods={root+n:(mods/n).read_bytes() for n in names}
assert all(x[:4]==b'\x7fELF' for x in newmods.values())
bl=('\n'.join(lines[:idx]+names+lines[idx:])+'\n').encode()
before=[make(n,v[0],bl) if n==load else v[2] for n,v in orig.items()]
inode=max(v[0][0] for v in orig.values())+1
before += [make(n,orig[root+'aux-hpd-bridge.ko'][0],v,inode+i) for i,(n,v) in enumerate(newmods.items())]
data=b''.join(before)+tail
new,_=entries(data)
assert set(new)-set(orig)==set(newmods) and not set(orig)-set(new)
assert [n for n in orig if orig[n][2]!=new[n][2]]==[load]
assert all(new[n][1]==v for n,v in newmods.items())
rd=gzip.compress(data,compresslevel=9,mtime=0);dt=Path('dp-on-v7/board-dp.dtb').read_bytes()
hdr=bytearray(base[:pg]);struct.pack_into('<I',hdr,16,len(rd));struct.pack_into('<I',hdr,1648,len(dt));hdr[576:596]=id_(rd,dt)
img=bytes(hdr)+base[pg:rs]+rd+bytes(align(len(rd))-len(rd))+dt+bytes(align(len(dt))-len(dt))
assert len(img)<=len(base)
(out/'boot_a.img').write_bytes(img+bytes(len(base)-len(img)))
(out/'ramdisk.cpio.gz').write_bytes(rd)
