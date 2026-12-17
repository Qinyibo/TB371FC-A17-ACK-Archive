"""Read dependency metadata with Android's -D mode only. No module loading."""
from pathlib import Path
from hashlib import sha256
import re,subprocess as sp,sys

prefix = [sys.argv[1], '-s', 'TB371FC-UNIT-A']
def adb(*args):
    return sp.check_output(prefix+list(args),timeout=16, text=True).strip()
def shell(cmd):
    return adb('shell','-T','set -e; '+cmd)
def state():
    assert shell('getprop ro.serialno')=='TB371FC-UNIT-A'
    assert shell('getprop sys.boot_completed')=='1'
    assert shell('cat /sys/class/drm/card0-DSI-1/dpms')=='Off'
    assert shell('grep "^tmpfs /dev " /proc/mounts').startswith('tmpfs /dev tmpfs rw,')
    assert shell('sha256sum /vendor/bin/modprobe').split()[0]=='9499580866f97f7bbb66ae718d48ddd3dd1a47cb69f188de572525488c90bf9f'
    return shell('cat /proc/sys/kernel/random/boot_id;cut -d " " -f1 /proc/modules|sort')
before=state()
rc = Path('init.tb371fc.rc').read_text()+Path('init.tb371fc.audio.rc').read_text()
seq=[]
for line in rc.splitlines():
    fields=line.split()
    if '/vendor/bin/modprobe' not in fields: continue
    assert fields[:7]==['exec','u:r:vendor_modprobe:s0','--','/vendor/bin/modprobe','-s','-d','/vendor/lib/modules']
    assert all(re.fullmatch('[a-z0-9A-Z_.=-]+',str(x)) and not x.startswith('-') for x in fields[7:])
    seq.append(fields[7:])
assert len(seq)==6
meta={name:h for h,name in (ln.split() for ln in Path('meta.sha256').read_text().splitlines())}
assert set(meta)=={'meta/modules.'+x for x in ('alias','load','dep','softdep')}
d=shell('mktemp -d /dev/m3deps.XXXXXXXX')
assert re.fullmatch('/dev/m3deps\\.[a-zA-Z0-9]{8}',d)
try:
    for name,h in meta.items():
        path=d+'/'+Path(name).name
        assert sha256(Path(name).read_bytes()).hexdigest()==h
        adb('push',name,path)
        assert shell('sha256sum '+path).split()[0]==h
    for args in seq:
        names=[n for n in args if '=' not in n]
        result=shell('/vendor/bin/modprobe -D -d '+d+' '+' '.join(args))
        paths=re.findall(r'/vendor/lib/modules/[a-z0-9A-Z_.-]+\.ko',result)
        for n in names:
            assert '/vendor/lib/modules/'+n+'.ko' in paths,(n,result)
        print('dry-run',args,paths,flush=True)
    print('6 calls, 15 modules, no load requested')
finally:
    shell('cd '+d+'; rm -f modules.alias modules.load modules.dep modules.softdep;cd /;rmdir '+d+'; test ! -e '+d)
    assert before==state()
    print('same boot, module list and blank display; removed tmpfs metadata')
