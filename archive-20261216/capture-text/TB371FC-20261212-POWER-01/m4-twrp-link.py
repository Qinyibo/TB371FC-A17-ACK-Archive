from gate2 import adb,sn,sp,run,mode
import time
from pathlib import Path
if mode()!="recovery": raise SystemExit("not TWRP")
port=r"USB\VID_18D1&PID_4EE7\TB371FC-UNIT-A"
def checkdev(p):
    b=sp.check_output(["pnputil.exe","/enum-devices","/connected","/instanceid",p,"/properties"],timeout=8)
    if p.encode() not in b or b"Port_#0001.Hub_#0001" not in b: raise SystemExit("port mismatch")
def reset(p):
    checkdev(p)
    sp.run(["pnputil.exe","/restart-device",p],check=True,timeout=10)
reset(port)
run("wait-for-disconnect",timeout=10)
try:
    run("wait-for-recovery",timeout=9)
except sp.TimeoutExpired:
    print("descriptor timeout, checking exact port",flush=True)
    reset(r"USB\VID_0000&PID_0002\5&47b74ae&0&1")
    run("wait-for-recovery",timeout=15)
print("received recovery",time.time(),flush=True)
cmd="""set -eu;set -o pipefail
cat /proc/uptime;getprop ro.twrp.version;getprop ro.serialno
test "$(getprop ro.serialno)" = TB371FC-UNIT-A
test "$(getprop ro.boot.slot_suffix)" = _a
test -n "$(getprop ro.twrp.version)"
cat /sys/class/power_supply/bms/capacity /sys/class/power_supply/bms/voltage_now
test ! -e /tmp/vendor-pwr.img
cat /proc/uptime
head -c 563146752 /dev/block/mapper/vendor_a |sha256sum
dmesg |grep -Ei 'PM: suspend|suspend entry|suspend exit|gadget|dwc3'|tail -12
cat /proc/uptime"""
sp.run([adb,"-s",sn,"shell",cmd],timeout=24,check=True)
