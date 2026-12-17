"""Local TB371FC measurement only. No display mode changes."""
from pathlib import Path
import hashlib, re, subprocess as sp, sys
adb=[sys.argv[1],'-s','TB371FC-UNIT-A']
def shell(cmd):
    return sp.check_output(adb+['shell','-T','set -e; '+cmd],text=True,timeout=12).strip()
panel='/sys/class/drm/card0-DSI-1/dpms'
expected=sys.argv[2]
if expected not in ('On','Off'):raise ValueError(expected)
if shell("getprop ro.serialno")!='TB371FC-UNIT-A' or shell("getprop ro.product.device")!='tb371fc': raise RuntimeError('wrong device')
if shell('getprop sys.boot_completed')!='1' or shell('cat '+panel)!=expected: raise RuntimeError('boot or DPMS mismatch')
if not shell('grep "^tmpfs /dev " /proc/mounts').startswith('tmpfs /dev tmpfs rw,'):raise RuntimeError('/dev not tmpfs')
sha='bd32e6b557d3cd7635fedbc3d631bda42821e7f505df33c2ae3b23458b4cbbc5'
if hashlib.sha256(Path('scanout').read_bytes()).hexdigest()!=sha: raise RuntimeError('host hash mismatch')
boot=shell('cat /proc/sys/kernel/random/boot_id')
d=shell('mktemp -d /dev/display32.XXXXXXXX')
if not re.fullmatch(r'/dev/display32\.[a-zA-Z0-9]{8}',d):raise ValueError(d)
prog=d+'/scanout'
try:
    sp.run(adb+['push','scanout',prog],check=True,timeout=10)
    if shell('sha256sum '+prog).split()[0]!=sha:raise RuntimeError('device hash mismatch')
    shell('chmod 700 '+prog)
    r=sp.run(adb+['shell','-T',prog],capture_output=True,text=True,timeout=8)
    print('boot',boot,'DPMS',expected,'status',r.returncode,r.stdout.strip(),r.stderr.strip())
    if expected=='Off':
        if r.returncode!=3 or 'panel inactive' not in r.stderr+r.stdout:raise RuntimeError('blank screen guard failed')
    elif r.returncode or 'measured=' not in r.stdout: raise RuntimeError('scanout unavailable')
finally:
    shell('rm -f '+prog+'; rmdir '+d+'; test ! -e '+d)
if shell('cat /proc/sys/kernel/random/boot_id')!=boot or shell('cat '+panel)!=expected: raise RuntimeError('device changed state')
print('DPMS unchanged, temporary file removed')
