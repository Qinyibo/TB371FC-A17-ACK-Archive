import gzip,hashlib,pathlib,struct,sys
base,kernel,out=map(pathlib.Path,sys.argv[1:])
orig=base.read_bytes()
assert hashlib.sha256(orig).hexdigest()=='7c590153f7bf149bc44d4d5f05cb81c7a1a681c45f385a19f9f9e106c6bbf7c7'
newkernel=kernel.read_bytes()
assert len(newkernel)<32*1024*1024
def info(b):
    u=lambda i:struct.unpack_from('<I',b,i)[0]
    assert b[:8]==b'ANDROID!' and u(36)==4096 and u(40)==2 and u(24)==0 and u(1632)==0
    a=lambda n:(n+4095)&~4095
    k=b[4096:4096+u(8)]; r0=4096+a(len(k)); r=b[r0:r0+u(16)]
    dt0=r0+a(len(r)); dt=b[dt0:dt0+u(1648)]
    assert not any(b[dt0+len(dt):])
    assert bootid(k,r,dt)==b[576:596]
    return k,r,dt
def bootid(k,r,dt):
    h=hashlib.sha1()
    for x in (k,r,b'',b'',dt):
        h.update(x); h.update(struct.pack('<I',len(x)))
    return h.digest()
def release(gz):
    raw=gzip.decompress(gz)
    offset=raw.index(b'Linux version ')
    return raw[offset:].split(b' ',3)[2]
pad=lambda x: x+b'\0'*((-len(x))%4096)
oldk,r,dt=info(orig)
assert release(oldk)==release(newkernel)==b'6.18.65-tb371fc-android16-firststage'
assert oldk!=newkernel
hdr=bytearray(orig[:4096]); struct.pack_into('<I',hdr,8,len(newkernel)); hdr[576:596]=bootid(newkernel,r,dt)
data=bytes(hdr)+pad(newkernel)+pad(r)+pad(dt)
assert len(data)<len(orig)==96*1024*1024
data=data+b'\0'*(len(orig)-len(data))
assert info(data)==(newkernel,r,dt)
with out.open('xb') as f:f.write(data)
readback=out.read_bytes()
assert readback==data and info(readback)==(newkernel,r,dt)
print(f'{hashlib.sha256(readback).hexdigest()}  {out.name}')
print('boot_v2=OK partition_bytes=100663296 unchanged=ramdisk,board_dtb')
