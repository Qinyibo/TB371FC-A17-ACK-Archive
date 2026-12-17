from gate2 import adb,root,sn
import subprocess as sp,csv,statistics,json
out=root/'pd2'
def read(c):
    s=sp.check_output([adb,'-s','<LAN-IP>:39557','shell','set -eu; set -o pipefail;'+c],timeout=40,text=True)
    return s
def check():
    v=read('getprop ro.serialno;cat /proc/sys/kernel/random/boot_id;cat /sys/class/power_supply/mm8013/{capacity,voltage_now}').split()
    if v[:2]!=[sn,'94254ec6-b6b8-4f94-a2ad-d255fabe4145'] or int(v[2])<25 or int(v[3])<3650000:raise RuntimeError(str(v))
    print(v)
check()
before=read('''cat /proc/uptime;cat /sys/class/power_supply/*/uevent;cat /sys/class/typec/port0/{power_operation_mode,orientation}
dd if=/sys/kernel/debug/regmap/0-02/registers bs=9 skip=5456 count=1
cat /proc/interrupts |grep -E "vbus-change|sig-tx|msg-rx$|tx-failed"
dumpsys battery
dumpsys activity service com.android.systemui/.SystemUIService |grep -iE 'mLevel=|mCharging='
ls -Zd /sys/class/power_supply/tcpm*/{current_max,current_now,voltage_max,voltage_min,voltage_now,type,online,usb_type}
dmesg |grep -iE "pmic-typec|healthd: battery|pdphy|tcpm|sm[b]1396"''')
(out/'wall-evidence.txt').open('x').write(before)
print('batteryinfo labels',sum(l.startswith('u:object_r:sysfs_batteryinfo:s0') for l in before.splitlines()))
for name,dev,n,h in [('boot','/dev/block/by-name/boot_a',61390848,'cddf4165bd501327862d23cbb458721411e4389f71a7779a9b5e42f424394e81'),('vendor','/dev/block/mapper/vendor_a',554713088,'bc0f77cae02a6833f24b3a67092a474c339c2d3dc5996024e9240cc747ef91b2')]:
    check()
    s=read(f'test -b {dev};head -c {n} {dev} |sha256sum').split()[0]
    print(name,n,s)
    if h!=s:raise RuntimeError(name)
    (out/'wall-readback.txt').open('a').write(f'{name} {n} {s}\n')
check()

