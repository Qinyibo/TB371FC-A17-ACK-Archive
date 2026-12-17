from gate2 import adb,sn,run,root
import subprocess as sp,sys
from time import monotonic
d=root/'boot-control'/sys.argv[1]
d.mkdir()
run('wait-for-device',timeout=160)
start=monotonic()
pid=run('shell','pidof android.hardware.boot-service.tb371fc',timeout=4)
if not pid.isdecimal():raise RuntimeError(pid)
print('PID',pid)
def follow(file,*args):
    return sp.Popen([adb,'-s',sn,*args],stdout=(d/file).open('xb'))
procs=[follow('hal.txt','logcat','-b','all','-v','monotonic','--pid='+pid),follow('kmsg','shell','dmesg -w')]
try:
    x=run('shell','getprop ro.serialno;getprop ro.boot.slot_suffix;cat /proc/uptime /proc/sys/kernel/random/boot_id /sys/class/block/{sdb,sdb1,sdb2,sdc,sde,sde11,sde34}/ro;ls -ld /dev/block/bootdevice;ls -l /dev/block/{sde,sde11} /dev/block/{bootdevice/by-name,by-name}/boot_a;cat /sys/class/power_supply/mm8013/{capacity,voltage_now};cat /proc/'+pid+'/status',timeout=4)
    (d/'state.txt').write_text(x)
    print(x[:530])
    if x.split()[:2]!=[sn,'_a']:raise ValueError(x)
    event=run('shell','logcat -b all -s BootControlTB371FC -e markBootSuccessful -m 1',timeout=26)
    print(event)
    (d/'event.txt').write_text(event)
    if 'failed' in event or 'readback=0' in event:
        print('Return to bootloader to stop loop',round(monotonic()-start,2))
        run('reboot','bootloader',timeout=8)
finally:
    for p in procs:
        if p.poll() is None:p.terminate()
        p.wait(timeout=6)
