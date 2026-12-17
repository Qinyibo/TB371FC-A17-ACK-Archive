from gate2 import adb,sn,battery,run,root
import re,sys
tag=sys.argv[1]
d=root/'boot-control'/tag
d.mkdir()
battery('device')
def take(name,cmd):
    x=run('shell','set -eu;set -o pipefail;'+cmd,timeout=25)
    (d/name).write_text(x+'\n',encoding='utf8')
    return x
bootid=run('shell','cat /proc/sys/kernel/random/boot_id')
print('boot id',bootid)
print(take('power','cat /sys/class/typec/port0/power_operation_mode /sys/class/power_supply/smb1396-cp/online /sys/module/tb371fc_smb1396_pps/parameters/enable /sys/class/power_supply/mm8013/{capacity,voltage_now,current_now,temp}'))
logs=root/'boot-control'/sys.argv[2]
k=(logs/'kernel.log').read_text(errors='replace')
log=(logs/'boot.log').read_text(errors='replace')+(root/'boot-control'/sys.argv[3]/'hal.txt').read_text(errors='replace')
assert 'Using AIDL version of IBootControl' in log
print([l for l in log.splitlines() if 'markBootSuccessful' in l][:3])
out=take('status','getprop sys.boot_completed;am get-started-user-state 0;getprop ro.boot.slot_suffix;service list|grep android.hardware.boot;ps -AZ|grep boot-service;bootctl get-current-slot;bootctl get-active-boot-slot;bootctl is-slot-marked-successful 0;echo success-query-rc=$?;cat /proc/uptime')
print(out)
assert out.splitlines()[0]=='1' and 'RUNNING_UNLOCKED' in out and 'android.hardware.boot.IBootControl/default' in out and 'hal_bootctl_default' in out
assert not re.search(r'markBootSuccessful failed|IBootControl HIDL versions 1\.1 and earlier are no longer supported|Checkpoint commit failed',log+k,re.I)
ro=take('readonly','for i in /sys/class/block/sd*; do echo "${i##*/} $(cat "$i/ro")";done')
rw=sorted(l.split()[0] for l in ro.splitlines() if l.endswith(' 0'))
print('writable',rw)
assert rw==['sda','sda11','sda15','sdb','sde']
h=take('boot.sha256','head -c 61390848 /dev/block/by-name/boot_a | sha256sum')
print('boot_a',h)
assert h.split()[0]=='a15f2c60a028e6b71e50e2fb79b20bdd7202a8e99d0013d0ec30d10e49e3fe17'
assert run('shell','cat /proc/sys/kernel/random/boot_id')==bootid
(d/'boot_id').write_text(bootid)
