from gate2 import adb,sn,run,root
from pathlib import Path
import sys,subprocess as sp,time
p=root/'m1-svc-audit'/sys.argv[1]
p.mkdir()
def snap(name):
    status=run('shell','cat /proc/sys/kernel/random/boot_id /proc/uptime /sys/class/typec/port0/{orientation,power_operation_mode} /sys/class/udc/a600000.usb/state /sys/class/power_supply/smb1396-cp/online;getprop init.svc.vendor.usb-tb371fc;pidof android.hardware.usb-service.tb371fc;ls -Z /sys/class/power_supply/tcpm*/ |grep -c sysfs_batteryinfo;dumpsys usb |sed -n "/port_manager={/,/usb_hal_version=/p"')
    (p/name).write_text(status)
    print(status[:220])
    return status
x=snap("first")
t=time.monotonic()
run('wait-for-disconnect',timeout=480)
print('Disconnected',time.monotonic()-t)
run('wait-for-device',timeout=120)
print('ADB restored',time.monotonic()-t)
y=snap("second")
(p/'events').write_text(run('shell','logcat -d -b all -v monotonic -s UsbPortTB371FC UsbPortManager UsbPortAidl UsbDeviceManager |tail -140'))
print('Same boot',x.splitlines()[0]==y.splitlines()[0], 'orientation change',x.splitlines()[2]!=y.splitlines()[2])
