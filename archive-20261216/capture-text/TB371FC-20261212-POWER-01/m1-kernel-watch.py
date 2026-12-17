from gate2 import adb,root,run,sn,battery
from pathlib import Path
import time,sys,subprocess as sp,runpy,hashlib,json
work=root/'m1-btf-01'
tag,=sys.argv[1:]
if tag not in ('native122','perfetto122'): raise SystemExit('tag')
helpers=runpy.run_path('m1-kernel-gate.py')
flight=json.loads((work/(tag+'-checked.json')).read_text())
if (work/(tag+'-flash.txt')).read_text().count('OKAY')<2: raise SystemExit('flash not confirmed')
d=work/(tag+'-live')
d.mkdir()
t=time.monotonic()
print(helpers['fast']('reboot'),flush=True)
run('wait-for-device',timeout=90-(time.monotonic()-t))
print('ADB after',time.monotonic()-t,flush=True)
def capture(name,cmd,timeout=20):
    x=run('shell','set -eu;set -o pipefail;'+cmd,timeout=timeout)
    (d/name).open('x',encoding='utf8').write(x+'\n')
    print(name,x[:430],flush=True)
    return x
battery('device')
capture('early','cat /proc/sys/kernel/random/boot_id /proc/uptime;uname -a;getprop ro.boot.slot_suffix;getprop ro.boottime.init.mount_all.early;cat /sys/class/typec/port0/power_operation_mode /sys/class/power_supply/smb1396-cp/online /sys/module/tb371fc_smb1396_pps/parameters/enable')
capture('kmsg','dmesg')
capture('stats','logcat -b all -d -v monotonic -s cpustatsd BpfLoader-rs BootControlTB371FC vold init')
capture('mounts','cat /proc/1/mountinfo |grep -E " /(mnt/vendor/persist|vendor/firmware_mnt|vendor/dsp|vendor/bt_firmware) "')
capture('power','test "$(cat /sys/class/typec/port0/power_operation_mode)" = default;test "$(cat /sys/class/power_supply/smb1396-cp/online)" = 0;echo N > /sys/module/tb371fc_smb1396_pps/parameters/enable;cat /sys/module/tb371fc_smb1396_pps/parameters/enable /sys/class/power_supply/smb1396-cp/online')
if run('shell','getprop sys.boot_completed')!='1':
    run('shell','logcat -d -b events -s boot_progress_enable_screen; if [ "$(getprop sys.boot_completed)" != 1 ]; then logcat -b all -e "sys.boot_completed=1|BOOT_COMPLETED for user 0|boot_progress_boot_complete|boot_completed=1|Boot completed for user 0" -m 1 adbd:S *:V;fi', timeout=max(1,90-(time.monotonic()-t)))
print('boot observation after',time.monotonic()-t,flush=True)
capture('status','cat /proc/uptime;getprop sys.boot_completed;getprop init.svc.cpustatsd;getprop init.svc.traced;getprop ro.boottime.init.mount_all.early;bootctl is-slot-marked-successful 0;am get-started-user-state 0;zcat /proc/config.gz |sha256sum')
capture('shell.log','logcat -d -b all -v monotonic -s cpustatsd BpfLoader-rs BootControlTB371FC vold perfetto')
capture('kmsg2','dmesg')
capture('services','getprop |grep -E "^\\[init[.]svc[.].*restarting"')
capture('boot-readback','head -c '+str(flight['bytes'])+' /dev/block/by-name/boot_a |sha256sum',45)
capture('maps','ls -lZ /sys/kernel/btf/vmlinux /sys/fs/bpf/cpustats;cat /sys/devices/system/cpu/online')
