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
    lfn=[]
    for i in range(0,len(buf),32):
        e=buf[i:i+32]
        if e[0]==0:break
        if e[0]==229:
            lfn=[]
            continue
        if e[11]==15:
            if e[0]&64:lfn=[]
            lfn.append((e[0]&63,e[13],e[1:11]+e[14:26]+e[28:32]))
            continue
        if e[11]&8:
            lfn=[]
            continue
        name=(e[:8].decode('ascii').rstrip()+'.'+e[8:11].decode('ascii').rstrip()).rstrip('.').lower()
        if lfn:
            chk=0
            for x in e[:11]:chk=(((chk&1)<<7)+(chk>>1)+x)&255
            assert all(seq==len(lfn)-i and cs==chk for i,(seq,cs,val) in enumerate(lfn))
            name=b''.join(r[2] for r in reversed(lfn)).decode('utf-16-le').split(chr(0))[0].lower()
            lfn=[]
        out[name]=struct.unpack_from('<HI',e,26)
    return out
image=lookup(read(root,entries*32))['image']
files=lookup(b''.join(chain(image[0])))
print('image contains',len(files),'entries')
for name in ['adspr.jsn','adspua.jsn','cdspr.jsn','slpir.jsn','slpius.jsn']:
    if name not in files:
        print(name,'NOT FOUND')
        continue
    c,n=files[name]
    assert 0<n<=8192
    raw=b''.join(chain(c))[:n]
    old=run('shell','sha256sum /vendor/firmware_mnt/image/'+name).split()[0]
    import json
    previous=sp.check_output([adb,'-s',sn,'exec-out','cat /vendor/firmware_mnt/image/'+name],timeout=6)
    assert hashlib.sha256(previous).hexdigest()==old
    print('CRLF-normalized match',raw.replace(b'\r\n',b'\n')==previous.replace(b'\r\n',b'\n'),'JSON equal',json.loads(raw)==json.loads(previous))
    new=hashlib.sha256(raw).hexdigest()
    print(name,n,'matches vendor',new==old,new)
