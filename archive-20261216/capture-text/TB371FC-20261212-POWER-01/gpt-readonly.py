from gate2 import run,adb,sn,battery
import struct,zlib,subprocess as sp,sys
from pathlib import Path
def read(lba,count):
    x=sp.run([adb,'-s',sn,'exec-out','dd if=/dev/block/sde bs=4096 skip=%d count=%d status=none'%(lba,count)],stdout=sp.PIPE,check=True).stdout
    if len(x)!=count*4096:raise RuntimeError((len(x),x[:72]))
    return x
def inspect(lba,other):
    h=bytearray(read(lba,1))
    assert h[:8]==b'EFI PART'
    size,crc=struct.unpack_from('<II',h,12)
    assert 92<=size<=4096 and struct.unpack_from('<QQ',h,24)==(lba,other)
    struct.pack_into('<I',h,16,0)
    assert zlib.crc32(h[:size])==crc
    start,n,width,entries_crc=struct.unpack_from('<QIII',h,72)
    assert width==128 and 1<=n<=256
    blocks=(n*width+4095)//4096
    first,end=struct.unpack_from('<QQ',h,40)
    assert (lba==1 and start==2 and start+blocks<=first) or (lba==last and start==end+1 and start+blocks<=last)
    parts=read(start,blocks)[:n*width]
    assert zlib.crc32(parts)==entries_crc
    print('header',lba,'CRC OK table',start,n,width,'CRC OK')
    return parts
battery('device')
assert run('shell','cat /sys/class/block/sde/queue/logical_block_size')=='4096'
for i,s in [(11,'a'),(34,'b')]:
    assert run('shell','readlink -f /dev/block/by-name/boot_'+s)=='/dev/block/sde'+str(i)
last=int(run('shell','cat /sys/class/block/sde/size'))//8-1
data=inspect(1,last)
assert data==inspect(last,1)
for i in range(0,len(data),128):
    e=data[i:i+128]
    name=e[56:].decode('utf-16-le').rstrip(chr(0))
    if name in ['boot_a','boot_b','abl_a','abl_b','recovery_a','recovery_b']:
        print(i//128+1,name,hex(int.from_bytes(e[48:56],'little')),hex(e[54]),'active',bool(e[54]&4),'success',bool(e[54]&64),'unbootable',bool(e[54]&128))

