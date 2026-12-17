from gate2 import root,battery,run
from difflib import unified_diff
battery('device',True)
base='/sys/devices/platform/soc@0/9c0000.geniqup/98c000.i2c/i2c-3/3-0055/power_supply/mm8013'
if run('shell','readlink -f /sys/class/power_supply/mm8013')!=base:
    raise SystemExit('Gauge moved')
attrs="capacity charge_full charge_full_design charge_now current_max current_now cycle_count health present status temp time_to_empty_avg time_to_full_avg type voltage_now"
def read():
    return run('shell','cd '+base+' && ls -Zd . '+attrs)+'\n'
old=read()
new=old.replace('u:object_r:sysfs:s0','u:object_r:sysfs_batteryinfo:s0')
if old.count('u:object_r:sysfs:s0')!=len(attrs.split())+1:raise SystemExit(old)
(root/'labels-before').open('x').write(old)
(root/'labels.diff').open('x').writelines(unified_diff(old.splitlines(True),new.splitlines(True),'live','mm8013'))
battery('device',True)
print(run('shell','set -eu;cat /proc/uptime; cd '+base+'; chcon u:object_r:sysfs_batteryinfo:s0 . '+attrs))
result=read()
(root/'labels-after').open('x').write(result)
if result.split()!=new.split():sys.exit(result)
print('labeled',len(attrs.split())+1)
