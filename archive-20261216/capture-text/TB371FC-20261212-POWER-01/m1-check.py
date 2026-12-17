from gate2 import root,run,battery
import sys,time,re,hashlib
step=sys.argv[1]
d=root/'pd2'/step
d.mkdir()
battery('device')
def save(name,cmd):
    v=run('shell','set -eu;set -o pipefail;'+cmd,timeout=30)
    (d/name).write_text(v+'\n',encoding='utf8')
    return v
s=save('init.txt','getprop sys.boot_completed;getprop ro.boot.slot_suffix;getprop ro.build.version.release;getprop ro.product.device;cat /proc/sys/kernel/random/boot_id;getprop init.svc.health-hal-2-1;cat /sys/class/power_supply/mm8013/uevent')
print(s[:205])
labs=save('labels.txt','ls -Zd /sys/class/power_supply/tcpm*/{current_max,current_now,voltage_max,voltage_min,voltage_now,type,online,usb_type}')
print('labels',labs.count('u:object_r:sysfs_batteryinfo:s0'),len(labs.splitlines()))
print(save('sepolicy.txt','sha256sum /vendor/etc/selinux/vendor_sepolicy.cil;getenforce;ls -Zd /sys/class/power_supply/mm8013/{capacity,voltage_now,status}'))
print(save('pd.txt','dd if=/sys/kernel/debug/regmap/0-02/registers bs=9 skip=5456 count=1;cat /sys/class/typec/port0/power_operation_mode;cat /proc/interrupts|grep -E "vbus-change|sig-tx|msg-rx$"; for m in qcom_pmic_tcpm mm8013;do od -An -tx1 /sys/module/$m/notes/.note.gnu.build-id;done'))
save('health.txt','dumpsys battery;dmesg |grep -iE "healthd:|health@|pmic-typec|smb5 icl|mm8013|hard-reset|tcpm|secilc"')
save('logcat.txt','logcat -b all -d |grep -iE "avc:.*(health@|hal_health|mm8013|tcpm-source-psy)|BatteryService:|hwservicemanager:.*fingerprint" |tail -125')
print(save('svc.txt','getprop init.svc.vendor.fps_hal;getprop init.svc.tb371fc_qseecomd;getprop init.svc.vendor.tb371fc_qseecomd;cat /proc/uptime;cat /proc/asound/pcm'))
if len(labs.splitlines())!=8 or labs.count('u:object_r:sysfs_batteryinfo:s0')!=8:sys.exit('label mismatch')

