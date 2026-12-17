from p0device import *
import zlib,struct
def block(l,count):
 x=sp.check_output(adb+['exec-out',f'su 0 dd if=/dev/block/sde bs=4096 skip={l} count={count} status=none'])
 check(len(x)==4096*count,(len(x),x[:20]))
 return x
def gpt(l,other):
 h=bytearray(block(l,1))
 size,crc=struct.unpack_from('<II',h,12)
 check(h[:8]==b'EFI PART' and 92<=size<=4096 and struct.unpack_from('<QQ',h,24)==(l,other),'gpt')
 struct.pack_into('<I',h,16,0)
 check(zlib.crc32(h[:size])==crc,'header')
 start,n,w,c=struct.unpack_from('<QIII',h,72)
 check(1<=n<=256 and w==128,'layout')
 d=block(start,(n*w+4095)//4096)[:n*w]
 check(zlib.crc32(d)==c,'entries')
 return d
check(sh('cat /sys/class/block/sde/queue/logical_block_size')=='4096','LBA')
check(sh('readlink -f /dev/block/by-name/boot_a')=='/dev/block/sde11','boot_a')
last=int(sh('cat /sys/class/block/sde/size'))//8-1
data=gpt(1,last)
check(gpt(last,1)==data,'gpt copies')
for i in (10,33):
 e=data[i*128:i*128+128];n=e[56:].decode('utf-16-le').strip('\0');f=e[54]
 print(n,hex(f),'active',bool(f&4),'successful',bool(f&64),'unbootable',bool(f&128),'tries',(f>>3)&7)
 if i==10:check(n=='boot_a' and (f&196)==68,'A')
info=sh('getprop ro.serialno; getprop ro.product.board; getprop ro.boot.slot_suffix;getprop ro.boot.verifiedbootstate;su 0 bootctl get-current-slot;su 0 bootctl is-slot-marked-successful 0;su 0 bootctl is-slot-bootable 0').split()
print(info)
check(info==['TB371FC-UNIT-A','spinel','_a','orange','0','1','1'],'identity')
cap,v=map(int,sh('cat /sys/class/power_supply/mm8013/{capacity,voltage_now}').split())
print(cap,v)
check(cap>=10 and v>=3650000,'battery')
print(root('head -c 109248512 /dev/block/mapper/vendor_a | sha256sum'))
