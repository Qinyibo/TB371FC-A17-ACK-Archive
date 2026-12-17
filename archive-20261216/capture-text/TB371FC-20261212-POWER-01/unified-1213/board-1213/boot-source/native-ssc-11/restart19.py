import sys,runpy,time
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parents[3]
sys.path.insert(0,str(root))
from gate2 import sn,run,battery
soc,uv,_=battery('device')
if soc<10 or uv<3650000:raise SystemExit("power")
old=run('shell','cat /proc/sys/kernel/random/boot_id')
record=here/('pas18-'+old+'.txt')
if not record.exists() or 'False' in record.read_text(encoding='utf8').splitlines()[-1] or not record.read_text(encoding='utf8').splitlines()[-1].endswith("True}"):
    raise SystemExit("not accepted")
if run('shell','getprop sys.boot_completed;getprop ro.boot.slot_suffix;bootctl is-slot-marked-successful 0;getprop init.svc.bootanim').split()!=['1','_a','1','stopped']:raise SystemExit("boot state")
print('previous',old)
t=time.monotonic()
run("reboot",timeout=20)
run('wait-for-device',timeout=90-(time.monotonic()-t))
print('adb',time.monotonic()-t)
new=run('shell','cat /proc/sys/kernel/random/boot_id')
if new==old:raise SystemExit('boot id unchanged')
print('new',new)
print(run('shell','getprop sys.boot_completed;cat /proc/asound/pcm;cat /proc/uptime'))
