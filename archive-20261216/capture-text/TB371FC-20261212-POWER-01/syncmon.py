from gate2 import battery,run,root
from threading import Event
import time, sys, csv
def sample():
    data=run('shell',"""set -eu
cd /sys/class/power_supply/mm8013
cat /proc/uptime capacity voltage_now current_now status charge_now temp
dumpsys battery | grep -E '^  (level:|status:|voltage:|temperature:)'
getprop init.svc.health-hal-2-1""").splitlines()
    prop=dict(x.strip().split(': ',1) for x in data[7:-1])
    return [data[0].split()[0], *data[1:7], *[prop[x] for x in ('level','voltage','status','temperature')],data[-1]]
battery('device')
start=time.monotonic()
with open(root/sys.argv[1],'x',newline='') as f:
    w=csv.writer(f)
    w.writerow('uptime soc uv ua state uah temp level mv status temperature health'.split())
    for i in range(int(sys.argv[2])):
        Event().wait(max(0,start+5*i-time.monotonic()))
        row=sample()
        w.writerow(row)
        f.flush()
        if int(row[2])<3550000 or int(row[1])<5: sys.exit("MM8013 HOLD")
