from gate2 import run,battery,root
import sys
p=root/'m1-svc-audit'/sys.argv[1]
p.mkdir()
def cap(f,c):
    r=run('shell','set -eu;set -o pipefail;'+c,timeout=25)
    (p/f).write_text(r+'\n',encoding='utf8')
    return r
battery('device')
status=cap('status','cat /proc/sys/kernel/random/boot_id /proc/uptime;getprop sys.boot_completed;am get-started-user-state 0;getprop ro.boot.slot_suffix;bootctl is-slot-marked-successful 0;getprop ro.boottime.init.mount_all.early;getprop init.svc.vendor.usb-tb371fc;service list |grep android.hardware.usb.IUsb/default;ps -AZ|grep usb-service;cat /sys/class/typec/port0/{orientation,power_operation_mode} /sys/class/udc/a600000.usb/state;cat /sys/class/power_supply/smb1396-cp/online;ls -Z /sys/class/power_supply/tcpm*/ |grep -c sysfs_batteryinfo;test -z "$(getprop init.svc.vendor.usb-hal-1-2)";test ! -e /vendor/bin/hw/android.hardware.usb@1.2-service-qti;test ! -e /vendor/etc/init/android.hardware.usb@1.2-service-qti.rc')
print(status)
assert status.splitlines()[2:6]==['1','RUNNING_UNLOCKED','_a','1'] and 'hal_usb_default' in status
port=cap('port','dumpsys usb |sed -n "/port_manager={/,/usb_hal_version=/p"')
assert all(x in port for x in ['is_simulation_active=false','id=port0','connected=true','current_mode=ufp','data_role=device','power_role=sink','usb_data_status=enabled','usb_hal_version=20'])
dev=cap('linker','/system/bin/linker64 --list /vendor/bin/hw/android.hardware.usb-service.tb371fc;sha256sum /vendor/bin/hw/android.hardware.usb-service.tb371fc')
assert 'ef0217388e096c4b810033be16a3b69e0ac257bbf891bb96bceadf816f07027e' in dev
print(dev.splitlines()[:4])
print(cap('regression','dumpsys sensorservice|grep "h/w sensors";dumpsys bluetooth_manager |sed -n "/^  State: /p";cmd wifi status|sed -n "1p";cat /proc/asound/pcm'))
print(cap('avc','dmesg |grep -E "hal_usb_default|UsbPortTB371FC"|tail -10')[:440])
ls=cap('restarting','getprop|grep "restarting"')
print(len(ls.splitlines()),'restarting')
assert 'usb-tb371fc' not in ls and 'usb-hal-1-2' not in ls
print(cap('usb-log','logcat -d -b all -v monotonic -s UsbPortManager UsbPortTB371FC UsbPortAidl|tail -45')[-400:])
assert run('shell','cat /proc/sys/kernel/random/boot_id')==status.splitlines()[0]
