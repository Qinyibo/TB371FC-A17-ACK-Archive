from gate2 import run,adb,root
from pathlib import Path
import subprocess,sys
key="debug.stagefright.c2-poolmask"
def prop():
    return run('shell','getprop '+key)
def check(value):
    if prop()!=value: raise ValueError("unexpected codec pool config")
check('851968')
pid=run('shell','getprop init.svc_debug_pid.vendor.tb371fc_codec2')
if not pid.isdecimal(): raise ValueError(pid)
log=root/'m4-venus'/sys.argv[1]
print('pid',pid,'cfg',prop(),flush=True)
try:
    run('shell','setprop '+key+' 983040')
    check("983040")
    subprocess.run([sys.executable,'-B','-u','m4-venus/pixels.py',adb,sys.argv[1],*sys.argv[2:]],check=True)
finally:
    run('shell','setprop '+key+' 851968')
    check('851968')
    print('restored',prop(),'pid',run('shell','getprop init.svc_debug_pid.vendor.tb371fc_codec2'))
    txt=run('shell','logcat -d -b main -v monotonic --pid='+pid+' |tail -48')
    (log/'pool.log').write_text(txt)
    print(txt[-860:])
