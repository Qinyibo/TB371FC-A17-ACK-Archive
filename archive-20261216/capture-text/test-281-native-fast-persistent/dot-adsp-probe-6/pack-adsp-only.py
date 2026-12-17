from pathlib import Path
import hashlib, struct, subprocess, tempfile
d=Path(__file__).resolve().parent
root=d.parent
sha=lambda x:hashlib.sha256(x).hexdigest()
align=lambda n:(n+4095)&~4095
name='test-281-adsp-pas-diagnostic.img'
def policy_id(parts):
    h=hashlib.sha1(usedforsecurity=False)
    for p in (parts[0],parts[1],b'',b'',parts[2]):
        h.update(p); h.update(struct.pack('<I',len(p)))
    return h.digest().ljust(32,b'\0')
def split(x):
    assert x[:8]==b'ANDROID!' and struct.unpack_from('<II',x,36)==(4096,2)
    assert struct.unpack_from('<IQI',x,1632)==(0,0,1660) and struct.unpack_from('<I',x,24)==(0,)
    ix=4096; p=[]
    for f in (8,16,1648):
        n=struct.unpack_from('<I',x,f)[0]
        assert n>0 and ix+align(n)<=len(x)
        p.append(x[ix:ix+n]); ix+=align(n)
    assert not any(x[ix:]) and bytes(x[576:608])==policy_id(p)
    return p
base=(root/'test-281-native-fast-persistent.img').read_bytes()
assert len(base)==100663296 and sha(base)=='ae16dbeccdcb928a4f616fd91e0a7a62013e5fe77374b77d7464998005e2d112'
ker,ram,old=split(base)
overlay=root/'dot-runtime-smoke-4/adsp-enable-only.DIAGNOSTIC.dtbo'
assert sha(overlay.read_bytes())=='60a26019d0cc08ab14c2158a7b8816c5b98a4b3a5c295cea96fc9b5721e88a8b'
with tempfile.TemporaryDirectory(prefix='tb371fc-adsp-dtb-') as w:
    a,b=Path(w)/'old.dtb',Path(w)/'new.dtb'
    a.write_bytes(old)
    path='/soc@0/remoteproc@17300000'
    assert subprocess.check_output(['fdtget',a,path,'status']).strip()==b'disabled'
    subprocess.run(['fdtoverlay','-i',a,'-o',b,overlay],check=True)
    assert subprocess.check_output(['fdtget',b,path,'status']).strip()==b'okay'
    def norm(z): return subprocess.check_output(['dtc','-q','-s','-I','dtb','-O','dts',z])
    import difflib
    diff=list(difflib.unified_diff(norm(a).decode().splitlines(),norm(b).decode().splitlines()))
    delta=[x.strip() for x in diff if x.startswith(('-','+')) and not x.startswith(('---','+++'))]
    assert len(delta)==2 and 'status = "disabled"' in delta[0] and 'status = "okay"' in delta[1], delta
    (d/'embedded-fdt-adsp-only.diff').write_text('\n'.join(diff)+'\n')
    dt=b.read_bytes()
new=bytearray(base[:4096])
struct.pack_into('<I',new,1648,len(dt))
new[576:608]=policy_id([ker,ram,dt])
buf=bytes(new)+b''.join(x.ljust(align(len(x)),b'\0') for x in (ker,ram,dt))
assert len(buf)<=len(base)
target=d/name
with target.open('xb') as f: f.write(buf.ljust(len(base),b'\0'))
actual=target.read_bytes()
assert split(actual)==[ker,ram,dt]
assert all(actual[i]==base[i] for i in range(4096) if i not in {*range(1648,1652),*range(576,608)})
(d/'SHA256SUMS').write_text(sha(actual)+'  '+name+'\n')
print(sha(actual),name)
