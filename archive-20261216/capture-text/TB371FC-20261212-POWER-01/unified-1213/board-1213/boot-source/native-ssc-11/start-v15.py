import time,subprocess
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[4]))
from gate2 import run,battery,mode
s,uv,_=battery('recovery')
if s<10 or uv<3650000:raise SystemExit('battery')
cmd='set -eu;set -o pipefail; head -c 102862848 /dev/block/mapper/vendor_a |sha256sum'
if run('shell',cmd).split()[0]!='b5ba52fdeaa57a2e2a31641e090831710594a2b89c4c30cb2c3d47d65bbe9663':raise SystemExit('bad vendor')
start=time.monotonic()
run("reboot",timeout=20)
run("wait-for-device",timeout=90-(time.monotonic()-start))
print('attached',time.monotonic()-start,run('shell','getprop ro.serialno; getprop ro.boot.slot_suffix;cat /proc/sys/kernel/random/boot_id /proc/uptime; getprop sys.boot_completed; getprop ro.vendor.build.fingerprint'))
print(run("shell","getprop ro.zygote;getprop ro.product.cpu.abilist;getprop sys.use_memfd;getprop init.svc.vendor.audio-effect-hal-aidl"))
with open("early-vendor15.log","x",encoding="utf8") as f:
    f.write(run('shell','logcat -b all -d -v monotonic -s init vold keystore2 apexd linker keymaster KeyMint BootControlTB371FC',timeout=90-(time.monotonic()-start)))
if run('shell','getprop sys.boot_completed')!='1':
    print(run('shell','logcat -b events -T 60 -m 1 -e boot_progress_enable_screen',timeout=90-(time.monotonic()-start)))
print('elapsed',time.monotonic()-start,run('shell','cat /proc/uptime;getprop sys.boot_completed;pidof system_server;getprop init.svc.bootanim'))
