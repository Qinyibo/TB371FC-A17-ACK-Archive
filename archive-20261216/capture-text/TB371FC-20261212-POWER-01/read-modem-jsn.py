from gate2 import adb,sn,run,battery
import struct,subprocess as sp,hashlib
battery("device")
assert run('shell','readlink -f /dev/block/by-name/modem_a;cat /sys/class/block/sde4/ro').split()==['/dev/block/sde4','1']
def read(offset,n):
    assert 0<=offset<414187520 and 0<n<=1048576 and offset+n<=414187520
    block=offset//4096
    skip=offset%4096
    count=(skip+n+4095)//4096
    data=sp.check_output([adb,'-s',sn,'exec-out',f'dd if=/dev/block/sde4 bs=4096 skip={block} count={count} status=none'],timeout=6)
    assert len(data)==count*4096
    return data[skip:skip+n]
b=read(0,512)
assert b[54:62]==b'FAT16   ' and b[-2:]==b'\x55\xaa'
sector,spc,res,nf,entries=struct.unpack_from('<HBHBH',b,11)
nfat=struct.unpack_from('<H',b,22)[0]
root=(res+nf*nfat)*sector
size=spc*sector
base=root+((entries*32+sector-1)//sector)*sector
print('sector',sector,'cluster',size,'root',root,'first data',base)
fat=read(res*sector,nfat*sector)
def chain(c):
    seen=set()
    while c<0xfff8:
        assert 2<=c<0xfff0 and c not in seen and len(seen)<64
        seen.add(c)
        yield read(base+(c-2)*size,size)
        c=struct.unpack_from('<H',fat,c*2)[0]
def lookup(buf):
    out={}
    for i in range(0,len(buf),32):
        e=buf[i:i+32]
        if e[0]==0:break
        if e[0]==229 or e[11]&8:continue
        name=(e[:8].decode('ascii').rstrip()+'.'+e[8:11].decode('ascii').rstrip()).rstrip('.').lower()
        out[name]=struct.unpack_from('<HI',e,26)
    return out
image=lookup(read(root,entries*32))['image']
files=lookup(b''.join(chain(image[0])))
print('image contains',len(files),'short names')
for name in ['adspr.jsn','adspua.jsn','cdspr.jsn','slpir.jsn','slpius.jsn']:
    if name not in files:
        print(name,'NO SHORT NAME')
        continue
    c,n=files[name]
    assert 0<n<=8192
    raw=b''.join(chain(c))[:n]
    old=run('shell','sha256sum /vendor/firmware_mnt/image/'+name).split()[0]
    new=hashlib.sha256(raw).hexdigest()
    print(name,n,'matches vendor',new==old,new)
