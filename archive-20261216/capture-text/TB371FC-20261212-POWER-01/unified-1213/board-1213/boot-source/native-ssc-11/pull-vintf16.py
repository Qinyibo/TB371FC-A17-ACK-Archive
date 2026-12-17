from pathlib import Path
import subprocess as sp,gzip,sys,tarfile,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[4]))
from gate2 import run,adb,sn
p=Path(sys.argv[1])
p.mkdir()
def get(name,cmd):
    raw=sp.check_output([adb,'-s',sn,'exec-out',cmd],timeout=30)
    (p/name).write_bytes(raw)
    return raw
assert run('shell','getprop sys.boot_completed;getprop ro.product.first_api_level; getprop apex.all.ready; uname -r').split()==['1','33','true','6.18.65-tb371fc-android16-firststage']
assert not run('shell','getprop ro.boot.product.hardware.sku; getprop ro.boot.product.vendor.sku')
assert run('shell','id -u')=='0'
cfg=get('config.gz','cat /proc/config.gz')
(p/'kernel.config').write_bytes(gzip.decompress(cfg))
paths=['apex/apex-info-list.xml']
for f in ['system','system_ext','vendor','odm','product']:
    if run('shell',f'if test -d /{f}/etc/vintf;then echo present;else echo absent;fi')=='present': paths.append(f+'/etc/vintf')
paths+=run('shell','cd / && find apex -mindepth 3 -maxdepth 3 -name vintf|grep -v @').split()
assert 'system/etc/vintf' in paths and 'vendor/etc/vintf' in paths and 'apex/com.android.hardware.audio/etc/vintf' in paths
print(paths)
get('vintf.tar','cd / && tar -cf - '+' '.join(paths))
with tarfile.open(p/'vintf.tar') as tf:
    assert all((m.isfile() or m.isdir()) and not m.name.startswith('/') and '..' not in Path(m.name).parts for m in tf)
    print('vintf entries',len(tf.getmembers()))
print(run('shell','cat /proc/sys/kernel/random/boot_id /proc/uptime; getprop sys.boot_completed;pidof system_server;bootctl is-slot-marked-successful 0'))
