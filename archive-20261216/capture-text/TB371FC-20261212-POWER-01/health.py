"""Host-only snapshot of the board's Health HAL and power inputs."""
from gate2 import run, battery, root
import sys

out=root/sys.argv[1]
out.mkdir()
def snapshot(name,cmd):
    battery('device')
    data=run('shell',cmd,timeout=35)
    (out/(name+'.txt')).write_text(data+'\n',encoding='utf-8')

snapshot('sources',"""set -eu
cat /proc/uptime
for supply in /sys/class/power_supply/*; do
    echo "=== $supply ==="
    readlink -f "$supply"
    ls -laZ "$supply/"
    cat "$supply/uevent"
    for field in capacity voltage_now current_now status temp online charge_type input_suspend charging_enabled input_current_limit charge_counter; do
        if test -e "$supply/$field"; then
            printf '%s=' "$field"
            cat "$supply/$field"
        fi
    done
done
cat /proc/uptime
dumpsys battery""")
snapshot('health',"""service list |grep -iE 'health|battery'
ps -AZ |grep -E 'health|batter(y|yd)'
getprop | grep -iE 'health|battery|charger'
getenforce
dumpsys android.hardware.health.IHealth/default
dumpsys battery
cat /sys/class/power_supply/mm8013/uevent""")
snapshot('kernel',"""dmesg |grep -iE 'health|battery|mm8013|pm8150b|power_supply|charger|avc: *denied|smb1396'""")
snapshot('android',"""logcat -d -v monotonic -b main -b system -b kernel |grep -iE 'healthd|BatteryService|power_supply|avc: *denied|IHealth|android.hardware.health|mm8013|pm8150b'""")
snapshot('ui',"""dumpsys activity service com.android.systemui/.SystemUIService BatteryController |grep -iE 'battery|mLevel=|mCharging=|mPluggedIn=|mPowerSave=' |head -45;cat /proc/uptime""")
