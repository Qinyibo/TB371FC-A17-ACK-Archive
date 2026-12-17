from pathlib import Path
import gzip,struct,hashlib,sys
p=Path(sys.argv[1]); old=Path('boot-v7-omx/boot_a.img').read_bytes()
u=lambda n:struct.unpack_from('<I',old,n)[0]
page=u(36); kh=u(8); rh=u(16); ds=u(1648)
al=lambda n:(n+page-1)//page*page
assert old[:8]==b'ANDROID!' and u(40)==2 and page==4096 and u(24)==0 and u(1632)==0
ks=page; rs=ks+al(kh); dts=rs+al(rh); end=dts+al(ds)
kernel=old[ks:ks+kh]; base=old[rs:rs+rh]; dt=old[dts:dts+ds]
assert not any(old[end:]), 'unexpected nonzero boot footer'
def sha(parts):
 h=hashlib.sha1()
 for part in parts:
  h.update(part);h.update(struct.pack('<I',len(part)))
 return h.digest()
assert old[576:596]==sha((kernel,base,b'',b'',dt)), 'base image ID offset mismatch'
raw=gzip.decompress(base); buf=bytearray(); off=0; replaced=0
pad=lambda n:(-n)&3
while off<len(raw):
 if raw[off:off+1]==b'\0':
  assert not any(raw[off:])
  buf.extend(raw[off:]);break
 assert raw[off:off+6] in (b'070701',b'070702')
 hdr=raw[off:off+110]; size=int(hdr[54:62],16); ns=int(hdr[94:102],16)
 nam=raw[off+110:off+110+ns]
 dat=off+110+ns+pad(110+ns); nxt=dat+size+pad(size)
 if nam.rstrip(b'\0').lstrip(b'./')==b'bin/vendor-overlay.erofs':
  z=(p/'vendor-overlay.erofs').read_bytes(); assert hdr[:6]==b'070701'
  buf.extend(hdr[:54]+f'{len(z):08x}'.encode()+hdr[62:]);buf.extend(raw[off+110:dat]);buf.extend(z);buf.extend(bytes(pad(len(z))));replaced+=1
 else: buf.extend(raw[off:nxt])
 off=nxt
assert replaced==1
rd=gzip.compress(buf,compresslevel=9,mtime=0)
header=bytearray(old[:page]);struct.pack_into('<I',header,16,len(rd));header[576:596]=sha((kernel,rd,b'',b'',dt))
new=bytes(header)+old[ks:rs]+rd+bytes(al(len(rd))-len(rd))+old[dts:end]
assert len(new)<=len(old)
(p/'boot_a.img').write_bytes(new+bytes(len(old)-len(new)))
(p/'ramdisk.cpio.gz').write_bytes(rd)
