from gate2 import run,root
import sys
d=root/'m2-baseline-01/svc02-android'
if run('shell','cat /proc/sys/kernel/random/boot_id')!=(d/'early').read_text().splitlines()[0]: sys.exit('boot changed')
s=run('shell',"""set -eu
set -o pipefail
cat /proc/uptime
getprop sys.boot_completed
bootctl is-slot-marked-successful 0
am get-started-user-state 0
test ! -e /sys/module/tb371fc_pmic2_pd
test -d /sys/firmware/devicetree/base/soc@0/spmi@c440000/pmic@2/adc@3100
readlink -f /sys/bus/spmi/devices/0-02/driver
cd /sys/bus/iio/devices/iio:device0
cat name
test "$(cat in_voltage_usb_in_v_16_label)" = usb_in_v_16
echo VBUS_uV
cat in_voltage_usb_in_v_16_input
echo gauge_pct_uV_uA
cat /sys/class/power_supply/mm8013/{capacity,voltage_now,current_now}
echo pump_online_enabled
cat /sys/class/power_supply/smb1396-cp/online /sys/module/tb371fc_smb1396_pps/parameters/enable
cat /sys/class/typec/port0/{power_operation_mode,power_role,data_role}
ls -Z /sys/class/power_supply/tcpm-source-psy-*/{current_now,current_max,voltage_now,voltage_max,voltage_min,online,usb_type,type} |grep -c sysfs_batteryinfo
dumpsys usb |grep current_mode
dumpsys thermalservice |grep "HAL Ready"
dumpsys sensorservice|grep "Total .*h/w sensors"
dumpsys bluetooth_manager|grep -E "State: +ON"
getprop init.svc.traced
getprop init.svc.cpustatsd
cat /sys/class/net/wlan0/operstate
ip -4 -o addr show wlan0|wc -l""")
print(s)
(d/sys.argv[1]).open('x').write(s+'\n')
