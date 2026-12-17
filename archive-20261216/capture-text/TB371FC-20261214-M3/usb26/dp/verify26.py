import gzip, hashlib, stat
from pathlib import Path
def extract(f):
    d=gzip.decompress(Path(f).read_bytes())
    i=0
    files={}
    while True:
        h=d[i:i+110]
        assert h[:6]==b'070701',(f,i)
        ino,m,u,g,l,t,size,ma,mi,rma,rmi,nlen,crc=[int(h[x:x+8],16) for x in range(6,110,8)]
        n=d[i+110:i+109+nlen].decode()
        assert d[i+109+nlen]==0
        p=(i+110+nlen+3)&~3
        if n=='TRAILER!!!':
            assert not any(d[p:])
            return files
        assert n not in files and not n.startswith('/') and '..' not in Path(n).parts
        assert not stat.S_ISLNK(m)
        assert not stat.S_ISREG(m) or l==1
        assert n=='.' or str(Path(n).parent) in files
        files[n]=(m,u,g,rma,rmi,hashlib.sha256(d[p:p+size]).hexdigest())
        i=(p+size+3)&~3
base=extract('baseline/ramdisk')
ctl=extract('native-control/unpacked/ramdisk')
ss=extract('test-ss/unpacked/ramdisk')
assert ctl.keys()==base.keys(),(ctl.keys()-base.keys(),base.keys()-ctl.keys())
print(len(base),len(ctl),len(ss))
delta=[n for n in base if base[n]!=ctl[n]]
print('changed',len(delta),delta[:3])
for n in delta:
    assert n.startswith('lib/firmware/') and base[n][0]==0o100777 and ctl[n][0]==0o100644 and base[n][1:]==ctl[n][1:],(n,base[n],ctl[n])
assert len(delta)==18
added=ss.keys()-ctl.keys()
assert added=={'lib/modules/'+n+'.ko' for n in ('ps5169','phy-qcom-qmp-combo','typec_displayport','aux-bridge')},added
for name in ['kernel','dtb']:
    assert Path('baseline',name).read_bytes()==Path('native-control/unpacked',name).read_bytes()
assert Path('baseline/kernel').read_bytes()==Path('test-ss/unpacked/kernel').read_bytes()
assert not ctl.keys()-ss.keys()
changed={n for n in ctl if ctl[n]!=ss[n]}
print('USB-only delta',added,changed)
assert changed <= {'lib/modules/modules.'+x for x in ('dep','softdep','alias','load')}
for k,v in ss.items():
    if k.startswith('lib/modules/'):
        assert hashlib.sha256(Path('hw/clean/boot',Path(k).name).read_bytes()).hexdigest()==v[-1]
    if stat.S_ISREG(v[0]): assert v[0]&0o022==0,k
print('cpio entries, payload, modes and ownership check PASS')

