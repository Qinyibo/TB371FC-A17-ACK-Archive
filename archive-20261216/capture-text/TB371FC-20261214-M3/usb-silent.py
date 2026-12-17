"""Read-only USB ADB streaming control for the installed Vendor21, no writes on Android."""
from pathlib import Path
import hashlib
import subprocess as sp
import time
import sys
import threading
import base64

adb = [sys.argv[1], '-s', 'TB371FC-UNIT-A', 'shell', '-T']
raw = Path(sys.argv[2])
size = 105164800
count = 21
sha = '7bee1e31878baf7cc16d9cfa40b0a8cc7e0e6711b50485fba96e1fb91e6829a3'
boot = '57dfca7f-236c-40be-b12c-a6f62e87762f'
def state():
    fields = sp.check_output(adb+['set -e; getprop ro.serialno; getprop ro.boot.slot_suffix; cat /proc/sys/kernel/random/boot_id /sys/class/drm/card0-DSI-1/dpms /sys/class/udc/*/current_speed /sys/class/power_supply/mm8013/capacity /sys/class/power_supply/mm8013/temp'],timeout=12).decode().splitlines()
    print(time.strftime('%F %T'), fields, flush=True)
    if fields[:5] != ['TB371FC-UNIT-A','_a',boot,'Off','high-speed'] or int(fields[5]) < 5 or int(fields[6]) >= 410:
        raise ValueError(fields)
state()
data=raw.read_bytes()
if len(data) != size or hashlib.sha256(data).hexdigest() != sha:
    raise ValueError(raw)
h=hashlib.sha256()
for i in range(count):
    h.update(data)
expected=h.hexdigest()
print('expected bytes, sha256',count*size,expected,flush=True)
def transfer(direction,cmd):
    t=time.monotonic()
    options = ['shell', '-T','-e','none'] if direction=='host-to-pad' else ['exec-out']
    with sp.Popen(adb[:3]+options+[cmd],stdin=sp.PIPE,stdout=sp.PIPE) as p:
        timer=threading.Timer(240, p.kill)
        timer.start()
        try:
            if direction=='host-to-pad':
                carry=b''
                for i in range(count):
                    for off in range(0,size,3145728):
                        chunk=carry+data[off:off+3145728]
                        cut=len(chunk)//3*3
                        p.stdin.write(base64.b64encode(chunk[:cut]))
                        carry=chunk[cut:]
                assert not carry
                p.stdin.close()
                actual=p.stdout.read().decode().split()[0]
            else:
                p.stdin.close()
                total=0
                d=hashlib.sha256()
                while b:=p.stdout.read(1024*1024):
                    total+=len(b)
                    d.update(b)
                if total!=count*size:
                    raise ValueError(total)
                actual=d.hexdigest()
            status=p.wait()
            if status or actual!=expected:
                raise RuntimeError((direction,status,actual))
        finally:
            timer.cancel()
    elapsed=time.monotonic()-t
    print(direction,actual,'%.3f sec %.2f MiB/s'%(elapsed,count*size/1048576/elapsed),flush=True)
    state()
transfer('host-to-pad','set -o pipefail; base64 -d | sha256sum')
transfer('pad-to-host','set -e; '+'; '.join(['head -c %d /dev/block/mapper/vendor_a'%size]*count))
print('Done verification',flush=True)
