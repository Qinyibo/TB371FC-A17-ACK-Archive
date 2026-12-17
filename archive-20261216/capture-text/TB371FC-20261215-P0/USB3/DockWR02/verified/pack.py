import gzip, hashlib, os, stat, sys, subprocess as sp, importlib.util
from pathlib import Path
spec=importlib.util.spec_from_file_location("boot",Path(os.environ['U'])/'pack-boot.py')
boot=importlib.util.module_from_spec(spec)
spec.loader.exec_module(boot)

import csv
root=Path.cwd()
name='lib/modules/ath11k.ko'
dt_id="1869a60c9d57a447d3c30800fb7547fb75d720af78b19165cb268e81b327c1f0"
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
base=Path(os.environ["WRE"])/'boot-wr01.img'
assert boot.digest(base)=='35ca16aed81b68a85f05187cad5a6e361c0f6e399719e8f0ff26e97129158c44'
args=boot.unpack(base,'stock',dt_id)
raw=gzip.decompress(Path('stock/ramdisk').read_bytes())
initial=parse(raw)
assert len(initial)==194 and serialize(initial)==raw
assert boot.digest(Path('stock/kernel'))==boot.digest(Path(os.environ['KNEW'])/'out/arch/arm64/boot/Image.gz')
def pack(stage,ram):
    dt='stock/dtb' if stage=='control' else stage+'.dtb'
    p=args.copy()
    for k,v in [('kernel','stock/kernel'),('dtb',dt),('ramdisk',ram)]:
        p[p.index('--'+k)+1]=v
    target=Path('boot-'+stage+'.img')
    sp.run(['mkbootimg',*p,'--output',target],check=True)
    assert target.stat().st_size<=100663296
    dest=stage+'-extract'
    assert boot.unpack(target,dest,boot.digest(Path(dt)))==args
    for part in ['kernel','ramdisk','dtb']:
        assert Path(dest,part).read_bytes()==Path(p[p.index('--'+part)+1]).read_bytes()
    print(stage,target.stat().st_size,boot.digest(target))
    return target
assert pack('control','stock/ramdisk').read_bytes()==base.read_bytes()
for stage in ['role','dp']:
    assert stage+' GATE_PASS' in Path('gate-boot.log').read_text().splitlines()
    folder=Path(stage)/'modules/boot'
    files={'lib/modules/'+x.name:x.read_bytes() for x in folder.iterdir()}
    rows=list(csv.DictReader(open(stage+'/gate/modules.tsv'),delimiter='\t'))
    assert all(boot.digest(folder/row['filename'])==row['sha256'] for row in rows if row['origin']=='boot')
    assert len(rows)==(119 if stage=='role' else 121)
    assert {k for k in initial if k.startswith('lib/modules/')}<=files.keys()
    delta={k for k,b in files.items() if k not in initial or initial[k][2]!=b}
    extras=['lib/modules/'+m+'.ko' for m in ('fsa4480','typec_displayport')]
    assert delta==(set() if stage=='role' else set(extras+['lib/modules/modules.'+k for k in ['dep','alias','load']])),delta
    ram='stock/ramdisk'
    if stage=='dp':
        entries={k:(a,b,files[k]) if k in files else (a,b,c) for k,(a,b,c) in initial.items()}
        trailer=entries.pop('TRAILER!!!')
        inos={int(v[0][6:14],16) for v in initial.values()}
        template=initial['lib/modules/ps5169.ko'][0]
        for path in extras:
            ino=max(inos)+1
            inos.add(ino)
            n=path.encode()+b'\0'
            h=template[:6]+f'{ino:08X}'.encode()+template[14:]
            ext=initial['lib/modules/ps5169.ko'][1][:32]+f'{len(n):08X}00000000'.encode()+n+bytes(-(110+len(n))%4)
            entries[path]=(h,ext,files[path])
        entries['TRAILER!!!']=trailer
        result=serialize(entries)
        assert parse(result)==entries
        ram='dp-ramdisk'
        Path(ram).write_bytes(sp.check_output(['gzip','-n','-9'],input=result))
    target=pack(stage,ram)
    after=parse(gzip.decompress(Path(stage+'-extract/ramdisk').read_bytes()))
    assert all(after[k][2]==b for k,b in files.items())
    assert all(after[k]==v for k,v in initial.items() if k not in delta)
    assert all(after[k][0][14:22]==b'000081A4' for k in delta-set(initial))
    print('delta',sorted(delta),'ath11k',hashlib.sha256(after[name][2]).hexdigest())
print('PACK_PASS')
