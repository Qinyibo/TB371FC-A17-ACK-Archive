import time,subprocess
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[4]))
from gate2 import run,battery,mode
s,uv,_=battery('recovery')
if s<10 or uv<3650000:raise SystemExit('battery')
cmd='set -eu;set -o pipefail; head -c 105164800 /dev/block/mapper/vendor_a |sha256sum'
if run('shell',cmd).split()[0]!='7bee1e31878baf7cc16d9cfa40b0a8cc7e0e6711b50485fba96e1fb91e6829a3':raise SystemExit('bad vendor')
start=time.monotonic()
run("reboot",timeout=20)
run("wait-for-device",timeout=90-(time.monotonic()-start))
print('attached',time.monotonic()-start,run('shell','getprop ro.serialno; getprop ro.boot.slot_suffix;cat /proc/sys/kernel/random/boot_id /proc/uptime; getprop sys.boot_completed; getprop ro.vendor.build.fingerprint'))
print(run("shell","getprop sys.use_memfd;getprop dalvik.vm.heapsize;getprop ro.zygote; getprop init.svc.vendor.bluetooth-default; getprop sys.boot_completed"))
with open("early21.log","x",encoding="utf8") as f:
    f.write(run("shell","logcat -b all -d -v monotonic -s init android.hardware.bluetooth.service.default vold keystore2 apexd linker",timeout=90-(time.monotonic()-start)))
