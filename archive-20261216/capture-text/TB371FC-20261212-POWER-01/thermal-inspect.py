from gate2 import run,adb,sn,battery,root
from pathlib import Path
import hashlib,subprocess as sp
battery('device')
name='android.hardware.thermal-service.tb371fc'
p=root/'m1-svc-audit'/name
digest=hashlib.sha256(p.read_bytes()).hexdigest()
f='/dev/tb371fc-thermal-'+digest[:12]
run('shell',f'set -eu;test ! -e {f};test "$(getprop sys.boot_completed)" = 1;grep -F " /dev tmpfs " /proc/mounts')
sp.run([adb,'-s',sn,'push',str(p),f],check=True,timeout=15)
try:
    assert run('shell','sha256sum '+f).split()[0]==digest
    run('shell','chmod 0700 '+f)
    print(run('shell',f'{f} --inspect'))
finally:
    run('shell','rm '+f)
