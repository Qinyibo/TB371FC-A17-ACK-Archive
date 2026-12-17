import gzip, hashlib, os, stat, sys, subprocess as sp, importlib.util
from pathlib import Path
spec=importlib.util.spec_from_file_location("boot",Path(os.environ['U'])/'pack-boot.py')
boot=importlib.util.module_from_spec(spec)
spec.loader.exec_module(boot)

import csv
root=Path.cwd()
base=Path(os.environ["C"])/'boot-ss03.img'
name='lib/modules/ath11k.ko'
dt_id="1869a60c9d57a447d3c30800fb7547fb75d720af78b19165cb268e81b327c1f0"
assert boot.digest(base)=="36c35f0136ed6016b37cf6d306774806bf02ab232c8918e5984f7464953663bd"
assert Path('check.log').read_text().endswith('ALL_PRECHECKS_PASSED\n')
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

args=boot.unpack(base,'before',dt_id)
kernel=root/'before/kernel'
assert boot.digest(kernel)==boot.digest(Path(os.environ['KNEW'])/'out/arch/arm64/boot/Image.gz')
raw=gzip.decompress(Path('before/ramdisk').read_bytes())
entries=parse(raw)
assert serialize(entries)==raw
assert len(entries)==194
for level in ('control','candidate'):
    r=root/level
    modules=r/'modules/boot'
    table=list(csv.DictReader((r/'gate/modules.tsv').open(), delimiter='\t'))
    mismatch=[f['name'] for f in table if f['live_match']!='1']
    assert mismatch==([] if level=='control' else ['ath11k']),mismatch
    assert all(f['sha256']==boot.digest(modules/f['filename']) for f in table if f['origin']=='boot')
    contents={'lib/modules/'+p.name:p.read_bytes() for p in modules.iterdir() if p.is_file()}
    inventory={k for k in entries if k.startswith('lib/modules/')}
    if inventory!=contents.keys(): raise ValueError(inventory ^ contents.keys())
    result={key:(v[0],v[1],contents[key]) if key in contents else v for key,v in entries.items()}
    delta=[key for key in entries if result[key]!=entries[key]]
    assert delta==([] if level=='control' else [name]),delta
    os.chdir(r)
    ram=serialize(result)
    Path('ramdisk').write_bytes(sp.check_output(['gzip','-n','-9'],input=ram))
    pack=args.copy()
    for part in ['kernel','dtb']: pack[pack.index('--'+part)+1]=str(root/'before'/part)
    img=Path('boot.img')
    sp.run(['mkbootimg',*pack,'--output',img],check=True)
    if level=='control':assert img.read_bytes()==base.read_bytes(),'SS03 control failed'
    assert img.stat().st_size<=100663296
    assert boot.unpack(img,'after',dt_id)==args
    assert boot.digest(kernel)==boot.digest(Path('after/kernel'))
    actual=parse(gzip.decompress(Path('after/ramdisk').read_bytes()))
    assert actual==result and list(actual)==list(entries)
    assert actual['lib/modules/modules.load']==entries['lib/modules/modules.load']
    print(level,len(actual),'entries; delta',delta,'image',img.stat().st_size,boot.digest(img))
    os.chdir(root)
print('PACKAGE_MATCH')
