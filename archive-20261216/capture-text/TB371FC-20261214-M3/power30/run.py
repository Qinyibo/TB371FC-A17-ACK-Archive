"""Run only the no-writer ADPF probe on the active lab boot."""
from pathlib import Path
import hashlib, re, sys, subprocess as sp
adb=[sys.argv[1],'-s','TB371FC-UNIT-A']
def run(*args):
    return sp.check_output(adb+list(args), timeout=25, text=True).strip()
def read(cmd):
    return run("shell","-T","set -e; "+cmd)
def check():
    assert read('getprop ro.serialno')=='TB371FC-UNIT-A'
    assert read('getprop ro.product.device')=='tb371fc'
    assert read('getprop sys.boot_completed')=='1'
    assert read('getprop init.svc.vendor.power-aidl')=='running'
    assert read('cat /sys/class/drm/card0-DSI-1/dpms')=='Off'
    assert read('cat /proc/sys/kernel/random/boot_id')=='57dfca7f-236c-40be-b12c-a6f62e87762f'
    assert read('id -u')=='0'
    assert read('getprop sys.use_memfd')=='true'
    assert read('sha256sum /vendor/bin/hw/android.hardware.power-service.tb371fc').split()[0]=='3f988624fa40ca0e837a007020bfc81eb3478321bb9f7d2483b4b2413dbf7637'
    assert read('grep "^tmpfs /dev " /proc/mounts').startswith('tmpfs /dev tmpfs rw,')
    print(read('cat /sys/class/drm/card0-DSI-1/dpms /sys/class/power_supply/mm8013/{capacity,current_now} /sys/devices/system/cpu/cpufreq/policy{0,4,7}/scaling_min_freq /sys/class/devfreq/3d00000.gpu/min_freq|xargs'),flush=True)
    return read('pidof android.hardware.power-service.tb371fc')
files={'session-test':'8210a44603888b9d8c22116e2c80e0b4b945c5d1c00ca187d4f70de4b967f19b','powerhint.json':'3b76d6369cb0eef06e87ed58fdfa026dc62d8c69449fdafedd961a2e8d3d3e41'}
pid=check()
assert pid.isdigit()
print('live power PID',pid)
for f,h in files.items():
    assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h
p=read('mktemp -d /dev/tb371fc-power.XXXXXXXX')
assert re.fullmatch('/dev/tb371fc-power\\.[a-zA-Z0-9]{8}',p)
try:
    for f,h in files.items():
        run('push',f,p+'/'+f)
        assert read('sha256sum '+p+'/'+f).split()[0]==h
    read('chmod 700 '+p+'/session-test')
    probe='cd '+p+'; export LD_LIBRARY_PATH=/vendor/lib64; '
    deps=read(probe+'/system/bin/linker64 --list '+p+'/session-test')
    assert 'libperfmgr.so' in deps and 'libfmq.so' in deps
    print('\n'.join(l for l in deps.splitlines() if 'libperfmgr' in l or 'libfmq' in l))
    print(read(probe+'timeout 8 '+p+'/session-test '+p+'/powerhint.json'))
finally:
    read('cd '+p+'; rm -f session-test powerhint.json;cd /;rmdir '+p+';test ! -e '+p)
    assert check()==pid
    print('temp directory removed, same service PID',pid)
