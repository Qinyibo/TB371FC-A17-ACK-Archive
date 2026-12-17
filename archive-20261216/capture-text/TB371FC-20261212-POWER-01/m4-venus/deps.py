from pathlib import Path
import sys,re,subprocess as sp
a,out=map(Path,sys.argv[1:])
path=a/'out/soong/.intermediates/external/v4l2_codec2'
libs={f.name:f for f in (out/'vendor/lib64').glob('*.so')}
for f in path.glob('*/*/android_vendor_arm64_armv8-a_shared/*.so'):
    assert f.name not in libs
    libs[f.name]=f
exe=out/'vendor/bin/hw/android.hardware.media.c2-default-service'
deps={}
unresolved=set()
def visit(f):
    if f.name in deps:return
    text=sp.check_output(['llvm-readelf','-d',f],text=True)
    need=re.findall(r'\(NEEDED\).*?\[(.*?)\]',text)
    assert need,f
    deps[f.name]=f
    for n in need:
        if n in libs:visit(libs[n])
        else:unresolved.add(n)
visit(exe)
print(len(deps),sum(f.stat().st_size for f in deps.values()))
print('system',sorted(unresolved))
print(' '.join(sorted(deps)))
import hashlib
for name,p in sorted(deps.items()):
    print(hashlib.sha256(p.read_bytes()).hexdigest(),name)
