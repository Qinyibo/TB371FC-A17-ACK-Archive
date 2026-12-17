from gate2 import run,battery,root
import hashlib,sys
assert __debug__
assert sys.argv[1] in ('check','to-fastboot')
battery('device')
d=root/'boot-control'
for name,sha,n,node in [
    ('boot-a17-early-ufs.img','affce3b2d7063894cc3ff308b6ca6ca4ba95f91689781ef57e2de179245cede9',61390848,None),
    ('boot-a17-qti-gpt2.img','a15f2c60a028e6b71e50e2fb79b20bdd7202a8e99d0013d0ec30d10e49e3fe17',61390848,'by-name/boot_a'),
    ('vendor-bootctl.img','735cfc248d6a6b80068319d32c23c94845825324cbdad0777e7aa03a18c9917c',555274240,'mapper/vendor_a')]:
    p=d/name
    assert p.stat().st_size==n
    with p.open('rb') as f:
        assert hashlib.file_digest(f,'sha256').hexdigest()==sha
    if node:
        value=run('shell',f'set -eu;set -o pipefail;head -c {n} /dev/block/{node} |sha256sum',timeout=50)
        assert value.split()[0]==sha,value
    print(name,n,sha,'device and file' if node else 'candidate')
assert run('shell','getprop sys.boot_completed;getprop ro.boot.slot_suffix;bootctl is-slot-marked-successful 0').split()==['1','_a','1']
s,u,c=battery('device',True)
if sys.argv[1]=='to-fastboot':
    assert s>=25 and u>=3650000
    print(run('reboot','bootloader'))
