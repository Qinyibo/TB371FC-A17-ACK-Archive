from gate2 import battery, run, root
from pathlib import Path
import difflib
import sys
services = ['tb371fc_qseecomd','vendor.fps_hal']
def status():
    return run('shell', 'set -e; '+ ';'.join('echo '+s+'=$(getprop init.svc.'+s+')' for s in services))+'\n'
if sys.argv[1:] != ['isolate']:
    sys.exit('Use isolate. Normal reboot restores original init configuration.')
battery('device', True)
old=status()
print(old,flush=True)
if old!='tb371fc_qseecomd=restarting\nvendor.fps_hal=running\n':
    sys.exit('Unexpected original state')
base=root/'before'
new=''.join(s+'=stopped\n' for s in services)
(base/'runtime.diff').open('x').writelines(difflib.unified_diff(old.splitlines(True),new.splitlines(True),'init.before','init.requested'))
for name,cmd in [('properties','getprop | grep -E "init.svc.*(fps_hal|qseecomd|fp_bringup)"'),('startup','cat /vendor/etc/init/init.tb371fc.fingerprint.rc /vendor/etc/init/android.hardware.biometrics.fingerprint@2.1-service.rc /vendor/etc/tb371fc-boot-media/start.sh /vendor/etc/permissions/android.hardware.fingerprint.xml /vendor/etc/vintf/manifest/android.hardware.biometrics.fingerprint@2.1-service.xml'),('kernel','dmesg | grep -E "fps_hal|FP_HMAC|tb371fc_qseecomd"'),('hmac','cat /dev/tb371fc-hmac.log'),('time','cat /proc/uptime')]:
    (base/(name+'.txt')).open('x',encoding='utf-8').write(run('shell',cmd)+'\n')
for s in services:
    battery('device',True)
    print(run('shell','setprop ctl.stop '+s),flush=True)
print(status())
