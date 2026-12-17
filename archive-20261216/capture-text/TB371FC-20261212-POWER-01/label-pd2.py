from gate2 import root,battery,run
import difflib,sys
battery('device',True)
fields={
    '/devices/platform/soc@0/c440000.spmi/spmi-0/power_supply/pm8150b-usb-observed':'online type',
    '/devices/platform/soc@0/8c0000.geniqup/888000.i2c/i2c-16/16-0034/power_supply/smb1396-cp':'online type current_max voltage_now status',
    '/devices/platform/soc@0/c440000.spmi/spmi-0/0-02/c440000.spmi:pmic@2:typec@1500/power_supply/tcpm-source-psy-c440000.spmi:pmic@2:typec@1500':'online type current_max current_now usb_type voltage_max voltage_min voltage_now'}
fields={k:v for k,v in fields.items() if k.split('/')[-1].startswith('tcpm-source-psy-')}
root=root/'pd2'
paths=[]
for sub,keys in fields.items():
    if run('shell','readlink -f /sys/class/power_supply/'+sub.split('/')[-1])!='/sys'+sub:raise RuntimeError(sub)
    paths.extend(sub+'/'+k for k in keys.split())
files=' '.join('/sys'+p for p in paths)
def labels():
    return run('shell','ls -Zd '+files)+'\n'
before=labels()
if before.count('u:object_r:sysfs:s0')!=len(paths):raise RuntimeError(before)
after=before.replace('u:object_r:sysfs:s0','u:object_r:sysfs_batteryinfo:s0')
(root/'usb-before.txt').open('x').write(before)
(root/'usb-labels.diff').open('x').writelines(difflib.unified_diff(before.splitlines(True),after.splitlines(True),'live','supplies'))
(root/'usb-labels.cil').open('x').writelines('(genfscon sysfs '+p+' (u object_r sysfs_batteryinfo ((s0) (s0))))\n' for p in paths)
battery('device',True)
print(run('shell','set -eu; chcon u:object_r:sysfs_batteryinfo:s0 '+files+';cat /proc/uptime'))
actual=labels()
(root/'usb-after.txt').open('x').write(actual)
if actual.split()!=after.split():sys.exit(actual)
print('labeled',len(paths))
