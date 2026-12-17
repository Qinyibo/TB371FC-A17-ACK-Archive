#!/usr/bin/env python3
"""Repack the exact R2 boot image with preverified R3 Image.gz, no device I/O."""
import gzip,hashlib,runpy,struct,sys
from pathlib import Path
base=Path(__file__).resolve().parent
r2=base.parents[1]/'TB371FC-281-FULL-USB-R2'/'boot-normal-a.img'
r1pack=base.parent/'dot-github-handoff'/'usb-r1'/'pack_usb_r1.py'
f=runpy.run_path(str(r1pack))
align,split,digest=f['align'],f['split'],f['digest']
old=r2.read_bytes()
assert hashlib.sha256(old).hexdigest()=='36ff107a7c043879fe9700fb951906bf3ca651b6df906bcd85defb5f1664225f'
head,kernel,ramdisk,dtb=split(old)
assert hashlib.sha256(gzip.decompress(kernel)).hexdigest()=='bcae3867256e4e648f29e1994c88e1ce32d0b2fa9d0f9cb2809bf9aafe65352a'
assert len(sys.argv)==3
image=Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(image).hexdigest()==sys.argv[2].lower()
raw=gzip.decompress(image)
assert raw[56:60]==b'ARM\x64' and b'tb371fc-usb-adb' in raw and b'tb371fc_adb_keepawake' in raw and b'TB371FC_SPLASH_EARLY' in raw
assert not any(head[608:1632])
old_cmd=head[64:576].split(b'\0',1)[0]
param=b' usb_f_fs.tb371fc_adb_keepawake=1'
assert param not in old_cmd and len(old_cmd+param)<512
new_header=bytearray(head)
new_header[64:576]=(old_cmd+param).ljust(512,b'\0')
struct.pack_into('<I',new_header,8,len(image))
new_header[576:608]=digest(image,ramdisk,dtb)
allowed=set(range(8,12))|set(range(64,608))
assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(head,new_header)))
rebuilt=bytes(new_header)+b''.join(p.ljust(align(len(p)),b'\0') for p in (image,ramdisk,dtb))
assert len(rebuilt)<=len(old)
rebuilt=rebuilt.ljust(len(old),b'\0')
assert split(rebuilt)==(bytes(new_header),image,ramdisk,dtb)
dest=base/'boot-usb-r3-candidate-a.img'
if dest.exists(): assert dest.read_bytes()==rebuilt
else:
 with dest.open('xb') as stream:stream.write(rebuilt)
assert dest.read_bytes()==rebuilt
print('R3_BOOT_VERIFIED',hashlib.sha256(rebuilt).hexdigest(),dest)
print('UNCHANGED_RAMDISK',hashlib.sha256(ramdisk).hexdigest(),'UNCHANGED_DTB',hashlib.sha256(dtb).hexdigest())
