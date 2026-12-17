from gate2 import adb,sn,root,run,battery
from time import monotonic
from pathlib import Path
import sys,subprocess as sp
d=root/'m1-svc-audit'/sys.argv[1]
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
    for log,args in [('boot.log',['logcat','-b','all','-v','monotonic','-s','BootControlTB371FC','vold','bootctl','update_verifier','update_engine','ShutdownThread','StorageManagerService','ActivityManager','BootControl','BootControlClient','UsbPortTB371FC','UsbPortManager','ThermalTB371FC','ThermalManagerService','servicemanager','linker']),('kernel.log',['shell','dmesg -w'])]:
        with (d/log).open('xb') as stream:
            logs.append(sp.Popen([adb,'-s',sn,*args],stdout=stream))
    battery('device')
    capture('first.txt','cat /proc/uptime /proc/sys/kernel/random/boot_id;getprop ro.boot.slot_suffix;cat /sys/class/typec/port0/power_operation_mode /sys/class/power_supply/smb1396-cp/online /sys/module/tb371fc_smb1396_pps/parameters/enable;dmesg |grep TB371FC_ANDROID_STORAGE;for n in /sys/class/block/sd*; do echo "${n##*/} $(cat "$n/ro")";done')
    capture('mounts.txt','cat /proc/1/mountinfo |grep -E " /(mnt/vendor/persist|vendor/firmware_mnt|vendor/dsp|vendor/bt_firmware) ";getprop ro.boottime.init.mount_all.early')
    run('shell','if [ "$(getprop sys.boot_completed)" != 1 ];then logcat -b all -e "sys.boot_completed=1|BOOT_COMPLETED for user 0|boot_progress_boot_complete|boot_completed=1|Boot completed for user 0" -m 1;fi',timeout=80)
    capture('screen.txt','cat /proc/uptime;getprop sys.boot_completed;getprop ro.boottime.init.mount_all.early;getprop ro.boot.slot_suffix;getprop init.svc.vendor.boot-tb371fc')
finally:
    for p in logs:
        if p.poll() is None:p.terminate()
        p.wait(timeout=6)
