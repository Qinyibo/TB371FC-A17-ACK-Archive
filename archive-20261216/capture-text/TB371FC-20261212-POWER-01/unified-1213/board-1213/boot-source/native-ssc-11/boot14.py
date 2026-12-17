import time,subprocess
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[4]))
from gate2 import run,battery,mode
s,uv,_=battery('recovery')
if s<10 or uv<3650000:raise SystemExit('battery')
cmd='set -eu;set -o pipefail; head -c 102858752 /dev/block/mapper/vendor_a |sha256sum'
if run('shell',cmd).split()[0]!='3ffc200b81d07955ca831f9fe5f5a9f64c30b21ab3ed08dc2beb2efe8afa0377':raise SystemExit('bad vendor')
start=time.monotonic()
run("reboot",timeout=20)
run("wait-for-device",timeout=90-(time.monotonic()-start))
print('attached',time.monotonic()-start,run('shell','getprop ro.serialno; getprop ro.boot.slot_suffix;cat /proc/sys/kernel/random/boot_id /proc/uptime; getprop sys.boot_completed; getprop ro.vendor.build.fingerprint'))
with open("early14.log","x",encoding="utf8") as f:
    f.write(run('shell','logcat -b all -d -v monotonic -s init vold keystore2 apexd linker keymaster KeyMint BootControlTB371FC',timeout=90-(time.monotonic()-start)))
if run('shell','getprop sys.boot_completed')!='1':
    print(run('shell','logcat -b events -T 60 -m 1 -e boot_progress_enable_screen',timeout=90-(time.monotonic()-start)))
print('elapsed',time.monotonic()-start,run('shell','cat /proc/uptime;getprop sys.boot_completed;pidof system_server;getprop init.svc.bootanim'))
