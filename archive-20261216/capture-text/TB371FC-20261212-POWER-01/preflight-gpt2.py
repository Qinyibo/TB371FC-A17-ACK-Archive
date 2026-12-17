from gate2 import run,battery,root
from pathlib import Path
from hashlib import sha256,file_digest
import sys
if not __debug__:raise RuntimeError('require assertions')
def power():
    s,v,c=battery('recovery')
    if s<25 or v<3650000:raise SystemExit('HOLD: recovery SOC <25 or voltage <3650mV')
power()
d=root/'boot-control'
backup=d/'gpt-baseline'
manifest=backup/'SHA256SUMS'
assert sha256(manifest.read_bytes()).hexdigest()=='f4199a8ac64a5c2e874e791ce2581e3f7a80c891a9361a6ac521eebbf43e39ae'
for line in manifest.read_text().splitlines():
    digest,f=line.split()
    assert sha256((backup/f).read_bytes()).hexdigest()==digest
print('GPT archive ok')
assert run('shell','getprop ro.product.device;getprop ro.twrp.version;readlink -f /dev/block/by-name/boot_a;readlink -f /dev/block/by-name/xbl_a').splitlines()==['TB371FC','3.7.1_12-0','/dev/block/sde11','/dev/block/sdb1']
for path,size,digest,target in [
    ('boot-a17-qti-gpt.img',61390848,'5cffe686024cfad3eb21893c1bb2b3dbbe27b23167aa914102b332a70503ce77','by-name/boot_a'),
    ('vendor-bootctl.img',555274240,'735cfc248d6a6b80068319d32c23c94845825324cbdad0777e7aa03a18c9917c','mapper/vendor_a'),
    ('boot-a17-qti-gpt2.img',61390848,'a15f2c60a028e6b71e50e2fb79b20bdd7202a8e99d0013d0ec30d10e49e3fe17',None)]:
    f=d/path
    assert f.stat().st_size==size
    with f.open('rb') as stream:assert file_digest(stream,'sha256').hexdigest()==digest
    if target:
        actual=run('shell',f'set -eu;set -o pipefail;head -c {size} /dev/block/{target} | sha256sum',timeout=65).split()[0]
        assert actual==digest,(target,actual)
    print(path,size,digest,'device match' if target else 'host only')
assert (d/'pack.log').read_text().count('entries=3212 unlabeled=0')==2
power()
print('Preflight complete. No partition changes.')
