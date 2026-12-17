from gate2 import run, root
from datetime import datetime
import csv,threading,re,sys
out=root/'boot-control'/sys.argv[1]
stop=threading.Event()
with out.open('x',newline='') as f:
    w=csv.writer(f)
    w.writerow(['local','uptime','percent','uV','uA','uAh','tenth_C','status','system_level','labels','pump_online','backlight'])
    for i in range(61):
        sample=run('shell','set -eu;set -o pipefail;test "$(getprop ro.serialno)" = TB371FC-UNIT-A;test "$(getprop sys.boot_completed)" = 1;cut -d " " -f1 /proc/uptime;cat /sys/class/power_supply/mm8013/{capacity,voltage_now,current_now,charge_now,temp,status};dumpsys battery |grep "^  level:";ls -Z /sys/class/power_supply/tcpm*/ |grep -c sysfs_batteryinfo;cat /sys/class/power_supply/smb1396-cp/online /sys/class/backlight/panel0-backlight/brightness',timeout=12).splitlines()
        assert len(sample)==11,sample
        sample[7]=int(sample[7].split(':')[1])
        w.writerow([datetime.now().isoformat(timespec='seconds'),*sample])
        f.flush()
        if int(sample[9])!=0 or int(sample[8])!=8:raise RuntimeError(sample)
        if i%5==0:print(sample,flush=True)
        if int(sample[1])>=25 and int(sample[2])>=3650000 and sample[7]>=25:
            print('Android power gate met; remeasure before any change',sample)
            break
        if i<60:stop.wait(60)
