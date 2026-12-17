from gate2 import run,battery,root
import re
battery("device")
s=run("shell","""set -eu
set -o pipefail
getprop sys.boot_completed
am get-started-user-state 0
cat /proc/uptime
head -c 554713088 /dev/block/mapper/vendor_a |sha256sum
head -c 61394944 /dev/block/by-name/boot_a |sha256sum
sha256sum /vendor/etc/selinux/vendor_sepolicy.cil
ls -Zd /sys/class/power_supply/tcpm*/{current_max,current_now,voltage_max,voltage_min,voltage_now,type,online,usb_type}
dd if=/sys/kernel/debug/regmap/0-02/registers bs=9 skip=5456 count=1
grep -E "sig-tx|msg-rx$" /proc/interrupts
cat /sys/class/power_supply/mm8013/{status,current_now,voltage_now,charge_now,temp,capacity}
dumpsys battery |grep -E '^  (status|level|temperature):'
dumpsys activity service com.android.systemui/.SystemUIService BatteryController |grep -E 'mLevel=|mCharging='
cat /sys/module/tb371fc_smb1396_pps/parameters/enable /sys/class/power_supply/smb1396-cp/online
dumpsys thermalservice |grep 'HAL Ready'""",timeout=50)
print(s)
assert s.count('u:object_r:sysfs_batteryinfo:s0')==8
assert "41168d4908910ea56c6a3bf740ad55c779188a3e9f4ce556cd18138977427515" in s
assert "4b6bfc33fe5464373bafad1f7d53c133e7b6f64140216f85774ea2ac50cd934b" in s
assert '1550: 07' in s
(root/'pd2'/'m1-readproof.txt').open('x',encoding='utf8').write(s+'\n')

