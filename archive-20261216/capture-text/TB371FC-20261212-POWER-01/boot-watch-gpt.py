from gate2 import adb,sn,root,run,battery
from time import monotonic
from pathlib import Path
import sys,subprocess as sp
d=root/'boot-control'/sys.argv[1]
d.mkdir()
t=monotonic()
try:
    run('wait-for-device',timeout=90)
except sp.TimeoutExpired:
    print('90s host observe: USB not yet online')
    run('wait-for-device',timeout=75)
print('ADB after',monotonic()-t)
logs=[]
def capture(name,cmd):
    value=run('shell','set -e;set -o pipefail;'+cmd,timeout=18)
    (d/name).write_text(value+'\n',encoding='utf8')
    print(name,value[-380:])
try:
    for log,args in [('boot.log',['logcat','-b','all','-v','monotonic','-s','BootControlTB371FC','vold','bootctl','update_verifier','update_engine','ShutdownThread','StorageManagerService','ActivityManager','BootControl','BootControlClient']),('kernel.log',['shell','dmesg -w'])]:
        with (d/log).open('xb') as stream:
            logs.append(sp.Popen([adb,'-s',sn,*args],stdout=stream))
    battery('device')
    capture('first.txt','cat /proc/uptime /proc/sys/kernel/random/boot_id;getprop ro.boot.slot_suffix;cat /sys/class/typec/port0/power_operation_mode /sys/class/power_supply/smb1396-cp/online /sys/module/tb371fc_smb1396_pps/parameters/enable;dmesg |grep TB371FC_ANDROID_STORAGE;for n in /sys/class/block/sd*; do echo "${n##*/} $(cat "$n/ro")";done')
    capture('status.txt','service list |grep android.hardware.boot;getprop init.svc.vendor.boot-tb371fc;ps -AZ |grep boot-service;bootctl get-current-slot;bootctl get-active-boot-slot;getprop sys.boot_completed')
    run('shell','if [ "$(getprop sys.boot_completed)" != 1 ];then logcat -b events -e "boot_progress_enable_screen|boot_progress_boot_complete|am_user_state_changed.*RUNNING_UNLOCKED" -m 1;fi',timeout=70)
    capture('result.txt','cat /proc/uptime;getprop sys.boot_completed;cmd user is-user-unlocked 0;getprop ro.boot.slot_suffix;bootctl get-current-slot;bootctl is-slot-marked-successful 0;logcat -d -b all -s BootControlTB371FC vold |grep -Ei "markboot|marked slot|IBootControl"')
    sp.run([sys.executable,'gpt-readonly.py'],stdout=(d/'gpt.txt').open('x'),check=True,timeout=20)
    print((d/'gpt.txt').read_text())
finally:
    for p in logs:
        if p.poll() is None:p.terminate()
        p.wait(timeout=6)
