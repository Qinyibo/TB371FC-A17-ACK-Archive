import hashlib,json,struct,subprocess
from pathlib import Path
d=Path(__file__).resolve().parent
root=d.parent
o=Path('/var/tmp/tb371fc-222-fbe-quota.kgMWlt')
k=Path('/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg/unpack_bootimg.py')
import tempfile,gzip
with tempfile.TemporaryDirectory(prefix='tb371fc-adsp-audit-') as tmp:
    t=Path(tmp)
    b=root/'test-281-native-fast-persistent.img'
    assert hashlib.sha256(b.read_bytes()).hexdigest()=='ae16dbeccdcb928a4f616fd91e0a7a62013e5fe77374b77d7464998005e2d112'
    subprocess.run(['python3','-B',str(k),'--boot_img',str(b),'--out',str(t)],check=True,stdout=subprocess.DEVNULL)
    z=(t/'kernel').read_bytes()
    kernel=gzip.decompress(z) if z[:2]==b'\x1f\x8b' else z
    saved=root.parent/'test-251-ack-splash-read'/'Image'
    iso=Path('/var/tmp/tb371fc-251-splash.cqJyne')
    assert hashlib.sha256(kernel).hexdigest()=='bcae3867256e4e648f29e1994c88e1ce32d0b2fa9d0f9cb2809bf9aafe65352a'
    assert kernel==saved.read_bytes()==(iso/'Image').read_bytes()
    print('281 embedded Image equals both archived and exact isolation build 251 Image',flush=True)
    (d/'candidate-kernel.sha256').write_text(hashlib.sha256(kernel).hexdigest()+'\n')
    base_rows=(o/'Module.symvers').read_text().splitlines()
    assert sorted(base_rows)==sorted((iso/'symvers.original').read_text().splitlines())
    target_rows=(iso/'objects/upper/vmlinux.symvers').read_text().splitlines()
    assert sorted(x for x in base_rows if x.split()[2]=='vmlinux')==sorted(target_rows)
    print('251 linked kernel export CRCs and archived full Module.symvers both match module cache',flush=True)
def sections(data):
    assert data[:6]==b'\x7fELF\x02\x01'
    off=struct.unpack_from('<Q',data,40)[0]
    size,n,i=struct.unpack_from('<HHH',data,58)
    s=[struct.unpack_from('<IIQQQQIIQQ',data,off+k*size) for k in range(n)]
    names=data[s[i][4]:s[i][4]+s[i][5]]
    return {names[x[0]:names.index(0,x[0])].decode():data[x[4]:x[4]+x[5]] for x in s}
mapping={x.split()[1]:int(x.split()[0],16) for x in (o/'Module.symvers').read_text().splitlines() if x.strip()}
mods=json.loads((root/'dot-runtime-smoke-4/281-audio-module-closure.json').read_text())['resolved']
order=[]
def push(name):
    if name in order: return
    for dep in mods[name]['depends']: push(dep)
    order.append(name)
push('qcom_q6v5_pas')
push('apr')
push('snd_soc_sm8250')
result=[]
for name in order:
    p=o/mods[name]['file']
    raw=p.read_bytes()
    sec=sections(raw)
    if '__versions' in sec:
        v=sec['__versions']; assert len(v)%64==0
        entries=[(str(v[i+8:i+64].split(b'\0',1)[0], 'ascii'),struct.unpack_from('<Q',v,i)[0]) for i in range(0,len(v),64)]
    else:
        ns=sec['__version_ext_names'].rstrip(b'\0').split(b'\0')
        cs=sec['__version_ext_crcs']
        assert len(cs)==len(ns)*4
        entries=[(n.decode(),struct.unpack_from('<I',cs,i*4)[0]) for i,n in enumerate(ns)]
    assert entries
    misses=[n for n,c in entries if mapping.get(n)!=c]
    result.append({'module':name,'path':str(p),'file':p.name,'symbol_count':len(entries),'wrong':misses,'sha256':hashlib.sha256(raw).hexdigest()})
(d/'audio-chain-abi.json').write_text(json.dumps(result,indent=2)+'\n')
print('PAS/APR/ASoC:',len(order),'modules,',sum(x['symbol_count'] for x in result),'symbol CRCs;',sum(len(x['wrong']) for x in result),'unmatched')
if any(x['wrong'] for x in result): raise SystemExit('Unmatched CRC, stop')
