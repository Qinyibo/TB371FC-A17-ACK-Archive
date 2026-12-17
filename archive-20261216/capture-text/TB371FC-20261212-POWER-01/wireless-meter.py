"""Host read-only telemetry using the tablet's authenticated TLS ADB serial."""
from gate2 import adb,root,sn
import subprocess as sp
import csv,sys,time
from threading import Event

target=sys.argv[1]
out=root/sys.argv[2]
expected=sys.argv[3]
listing=sp.check_output([adb,'devices','-l'],timeout=5,text=True)
print(listing,flush=True)
if not any(x.split()[:2]==[target,'device'] for x in listing.splitlines()):sys.exit('ADB transport not ready')
def get(cmd):
    return sp.check_output([adb,'-s',target,'shell',cmd],timeout=10,text=True).strip().splitlines()
if get("getprop ro.serialno;cat /proc/sys/kernel/random/boot_id")!=[sn,expected]:
    sys.exit('Different device or boot')
probe="""set -eu
cut -d' ' -f1 /proc/uptime
cd /sys/class/power_supply/mm8013
cat capacity voltage_now current_now status charge_now temp
cat /sys/class/backlight/panel0-backlight/brightness
cat /sys/class/power_supply/pm8150b-usb-observed/online /sys/class/typec/port0/power_operation_mode
cat /sys/class/power_supply/tcpm*/usb_type /sys/class/power_supply/tcpm*/voltage_now /sys/class/power_supply/tcpm*/current_max
cat /sys/class/power_supply/smb1396-cp/online /sys/class/power_supply/smb1396-cp/status
for supply in /sys/class/power_supply/*;do
    for prop in charge_type input_suspend charging_enabled input_current_limit; do
        if test -f "$supply/$prop"; then
            echo "${supply##*/}.$prop=$(cat "$supply/$prop")"
        fi
    done
done
dumpsys battery | awk '$1=="level:" || $1=="status:" || $1=="voltage:" {print $2}'"""
with open(out,'x',newline='') as f:
    w=csv.writer(f)
    w.writerow('uptime soc uv ua status uah temp brightness online mode type tcpm_uv tcpm_max cp_online cp_status extra android_status android_soc android_mv'.split())
    start=time.monotonic()
    for i in range(int(sys.argv[4])):
        Event().wait(max(0,start+i*6-time.monotonic()))
        values=get(probe)
        if len(values)<18:sys.exit('Short power snapshot '+str(values))
        w.writerow(values[:15]+[' '.join(values[15:-3])]+values[-3:])
        f.flush()
        print(values[:12],flush=True)
        if int(values[1])<5 or int(values[2])<3550000:sys.exit('MM8013 HOLD')
