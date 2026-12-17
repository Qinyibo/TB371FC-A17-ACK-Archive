# Boot75 single-driver test. Runs on the build host only.
import gzip, hashlib, os, stat, sys, subprocess as sp, importlib.util
from pathlib import Path
spec=importlib.util.spec_from_file_location("boot",Path(os.environ['U'])/'pack-boot.py')
boot=importlib.util.module_from_spec(spec)
spec.loader.exec_module(boot)
base=Path(os.environ['M'])/'boot75/boot-control75.img'
modules=Path(os.environ['W'])/'modules/boot'
if boot.digest(base)!='923306376dfa80d92d684f3c66572c8438ffededdccc41dfebd08221f1645c90':
    raise ValueError('Boot75 SHA')
name='lib/modules/ath11k.ko'
replacement=(modules/'ath11k.ko').read_bytes()
if hashlib.sha256(replacement).hexdigest()!='615cfe99b694b2903c4da8e873e4c3179c08f0ed0554431cd984585561533abb':
    raise ValueError('module SHA')
def parse(data):
    pos=0
    entries={}
    while True:
        hdr=data[pos:pos+110]
        if hdr[:6]!=b'070701':raise ValueError(pos)
        mode,nlink,size,nlen=[int(hdr[i:i+8],16) for i in (14,38,54,94)]
        start=(pos+110+nlen+3)&~3
        n=data[pos+110:pos+109+nlen].decode()
        if n in entries or start+size>len(data):raise ValueError(n)
        if n==name and (not stat.S_ISREG(mode) or nlink!=1):raise ValueError(mode)
        entries[n]=(hdr[:54],data[pos+62:start],data[start:start+size])
        pos=(start+size+3)&~3
        if n=='TRAILER!!!':
            if any(data[pos:]):raise ValueError("trailing archive")
            return entries
def serialize(entries):
    out=bytearray()
    for pre,post,payload in entries.values():
        out.extend(pre+('%08X'%len(payload)).encode()+post+payload)
        out.extend(bytes(-len(out)%4))
    out.extend(bytes(-len(out)%512))
    return bytes(out)
args=boot.unpack(base,'before',boot.DTB)
raw=gzip.decompress(Path('before/ramdisk').read_bytes())
entries=parse(raw)
if hashlib.sha256(entries[name][2]).hexdigest()!='4892106d5b7596eb2df2246aee66f322eef527c352532f00d79b4ed3b627b7e7':
    raise ValueError('prior module')
new=entries.copy()
new[name]=(*entries[name][:2],replacement)
if {k.rsplit('/',1)[1]:v[2] for k,v in new.items() if k.startswith('lib/modules/') and k.endswith('.ko')}!={p.name:p.read_bytes() for p in modules.glob('*.ko')}:
    raise ValueError('module delivery mismatch')
Path('ramdisk').write_bytes(sp.check_output(['gzip','-n','-9'],input=serialize(new)))
pack=args.copy()
for part in ['kernel','dtb']:pack[pack.index('--'+part)+1]='before/'+part
image=Path('boot-wifi01.img')
sp.run(['mkbootimg',*pack,'--output',image],check=True)
if image.stat().st_size>96*1024*1024:raise ValueError(image.stat())
if boot.unpack(image,'after',boot.DTB)!=args or boot.digest(Path('before/kernel'))!=boot.digest(Path('after/kernel')):raise ValueError('envelope drift')
actual=parse(gzip.decompress(Path('after/ramdisk').read_bytes()))
if actual!=new or list(actual)!=list(entries):raise ValueError('archive mismatch')
print('verified',len(actual),'records, delta',[k for k in entries if entries[k]!=actual[k]])
print(image,image.stat().st_size,boot.digest(image))
