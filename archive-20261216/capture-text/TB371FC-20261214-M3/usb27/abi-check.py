"""Compare only dynamic ELF metadata against the same live tablet. No writes on device."""
import hashlib,io,sys,subprocess as sp
from pathlib import Path
from elftools.elf.elffile import ELFFile
def adb(cmd):
    return sp.check_output([sys.argv[1],'-s','TB371FC-UNIT-A','exec-out',cmd],timeout=15)
assert adb('getprop ro.serialno').strip()==b'TB371FC-UNIT-A'
assert adb('cat /sys/class/drm/card0-DSI-1/dpms').strip()==b'Off'
def elf(b):
    f=ELFFile(io.BytesIO(b))
    assert f.elfclass==64 and f['e_machine']=='EM_AARCH64'
    return f
app=Path('android.hardware.usb.gadget-service.tb371fc').read_bytes()
a=elf(app)
assert a.header.e_entry and a['e_type']=='ET_DYN'
loads=[s['p_align'] for s in a.iter_segments() if s['p_type']=='PT_LOAD']
assert loads and min(loads)>=16384
print('candidate',len(app),hashlib.sha256(app).hexdigest(),'alignments',loads)
names={t.needed for t in a.get_section_by_name('.dynamic').iter_tags('DT_NEEDED')}
assert names=={'libbinder_ndk.so','liblog.so','libdl.so','libc.so','libm.so'}
def symbols(f,imports):
    ver=f.get_section_by_name('.gnu.version')
    vn=f.get_section_by_name('.gnu.version_r' if imports else '.gnu.version_d')
    vs={}
    for v,aux in vn.iter_versions():
        if imports:
            for d in aux: vs[d['vna_other']]=d.name
        else: vs[v['vd_ndx']]=next(aux).name
    for i,s in enumerate(f.get_section_by_name('.dynsym').iter_symbols()):
        if s.name and (s['st_shndx']=='SHN_UNDEF')==imports:
            if not imports and s['st_other']['visibility'] not in ('STV_DEFAULT','STV_PROTECTED'):continue
            n=ver.get_symbol(i)['ndx']
            yield s.name,vs[n&32767] if isinstance(n,int) else None,s['st_info']['bind']
pool=set()
for n in sorted(names):
    path=('/system/lib64/' if n in ('libbinder_ndk.so','liblog.so') else '/apex/com.android.runtime/lib64/bionic/')+n
    raw=adb('cat '+path)
    assert hashlib.sha256(raw).hexdigest()==adb('sha256sum '+path).decode().split()[0]
    print(n,len(raw),hashlib.sha256(raw).hexdigest())
    for sym,ver,bind in symbols(elf(raw),False):
        pool.add((sym,ver))
        pool.add((sym,None))
need=list(symbols(a,True))
missing=[(s,v,k) for s,v,k in need if (s,v) not in pool]
print('imports',len(need),'unresolved',missing)
assert not missing
print('ELF metadata PASS. No on-device executable launched.')
