from gate2 import run,battery,root
from pathlib import Path
import sys
d=root/'m1-svc-audit'/'thermal01-live'
def cap(name,cmd):
    x=run('shell','set -eu;set -o pipefail;'+cmd,timeout=20)
    (d/(sys.argv[1]+'-'+name)).open('x',encoding='utf8').write(x+'\n')
    return x
s=cap("status","cat /proc/sys/kernel/random/boot_id /proc/uptime;getprop sys.boot_completed;getprop init.svc.vendor.thermal-tb371fc;getprop init.svc.thermal-engine;ps -AZ |grep thermal; service list |grep IThermal;ls -Z /vendor/bin/hw/*thermal*;sha256sum /vendor/bin/hw/android.hardware.thermal-service.tb371fc")
print(s)
t=cap("thermal","dumpsys thermalservice")
print('\n'.join(v[:180] for v in t.splitlines() if any(p in v for p in ['HAL Ready','mName=cpu0-thermal','mName=mm8013','mName=gpu-top','HAL connection','CoolingDevice{'] ))[:950])
print(cap("states",'for p in /sys/class/thermal/cooling_device*;do cat "$p"/type "$p"/cur_state;done;for p in /sys/devices/system/cpu/cpufreq/policy*;do echo "$p";cat "$p"/scaling_cur_freq "$p"/scaling_max_freq;done;cat /sys/class/thermal/thermal_zone1/temp;cat /sys/class/power_supply/mm8013/temp'))
print(cap("deps","/system/bin/linker64 --list /vendor/bin/hw/android.hardware.thermal-service.tb371fc"))
assert "HAL Ready: true" in t and 'hal_thermal_default' in s and "937d8f5ac3c9c58474acab56fc745f838decc7d10a7f32f4942722438e1ddfc7" in s
