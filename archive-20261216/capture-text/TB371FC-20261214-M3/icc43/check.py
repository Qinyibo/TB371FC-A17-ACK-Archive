from pathlib import Path
from struct import unpack_from
from hashlib import sha256
from collections import Counter
import gzip,os,re,subprocess as sp
def ok(predicate,message):
    if not predicate:raise ValueError(message)
def sha(b):return sha256(b).hexdigest()
def raw(*args):return sp.check_output(args,text=True)
t=Path(os.environ['t43'])
base=Path(os.environ['ud'])/'base01/out'
evidence=Path(os.environ['out43'])
boot=(Path(os.environ['ep'])/'boot-afe20.img').read_bytes()
ok(sha(boot)=='565217dcfd7585098814e79d49db6c3afa0b2728a502f0547663f12a872b5f59','different boot')
ok(boot[:8]==b'ANDROID!' and unpack_from('<I',boot,40)[0]==2,'not v2')
ksize=unpack_from('<I',boot,8)[0]
page=unpack_from('<I',boot,36)[0]
blob=boot[page:page+ksize]
ok(blob==(base/'arch/arm64/boot/Image.gz').read_bytes(),'kernel mismatch')
data=gzip.decompress(blob)
print('Boot20 Image.gz matches',sha(blob))
syms={'_text','icc_debugfs_client_init','debugfs_create_str'}
addresses={s[2]:int(s[0],16) for line in (base/'System.map').read_text().splitlines() if len(s:=line.split())==3 and s[2] in syms}
calls=[]
origin=addresses['icc_debugfs_client_init']
for n in range(0,0x1b8,4):
    word=unpack_from('<I',data,origin-addresses['_text']+n)[0]
    if word>>26!=0b100101:continue
    imm=word&0x3ffffff
    if imm>=0x2000000:imm-=0x4000000
    if origin+n+4*imm==addresses['debugfs_create_str']:
        calls.append(n+4)
        print(f'Boot20 call +{n:#x} -> debugfs_create_str, return +{n+4:#x}')
dmesg=(evidence/'device.log').read_text()
real=[int(o,16) for o in re.findall(r'icc_debugfs_client_init\+0x([a-f0-9]+)/0x1b8',dmesg)]
ok(real==calls and len(real)==2,'request a new trace')
old=t/'base.o'
new=t/'clean/icc-core.o'
second=t/'repro/fresh/icc-core.o'
def globals_of(obj):
    return sorted(line.split()[-1] for line in raw('llvm-nm','-g','--defined-only',obj).splitlines())
def refs(obj):
    return set(line.split()[-1] for line in raw('llvm-nm','-u',obj).splitlines())
def audit(obj):
    ok(globals_of(old)==globals_of(obj),'ICC global interface changed')
    strings=set(raw('llvm-strings',obj).splitlines())
    ok({'interconnect_summary','interconnect_graph'}<=strings,'topology missing')
    ok(not {'test_client','icc-debugfs-client'}&strings,'test client present')
    ok('debugfs_create_str' not in refs(obj),'writable string request')
    ok(not (refs(obj)-refs(old)),'new references')
    ok('icc_set_bw' in globals_of(obj),'bandwidth API')
for obj in [new,second]:audit(obj)
ok(new.read_bytes()==second.read_bytes(),'ICC object mismatch')
print('2 independent ICC objects identical',sha(new.read_bytes()))
print('Unchanged global definitions',len(globals_of(new)),'including icc_set_bw. Summary and graph preserved.')
print('Removed imports',sorted(refs(old)-refs(new)))
try:audit(old)
except ValueError as e:
    if str(e)!='test client present':raise
    print('Original negative control rejected:',e)
else:raise ValueError('accepted old client')
