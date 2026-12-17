from gate2 import run,battery,root
import time,sys
name,how=sys.argv[1:]
if how not in ("twrp","probe"): sys.exit("mode")
dir=root/'m2-baseline-01'/name
dir.mkdir()
def snap(key,cmd,n=190):
    value=run("shell","set -eu;set -o pipefail;"+cmd,timeout=30)
    (dir/key).open("x",encoding="utf8").write(value+"\n")
    print(key,value[:n],flush=True)
    return value
if how=="twrp":
    battery("recovery",True)
    start=time.monotonic()
    run("reboot")
    run("wait-for-device",timeout=90-(time.monotonic()-start))
    print("ADB",time.monotonic()-start,flush=True)
battery("device")
snap("early","cat /proc/sys/kernel/random/boot_id /proc/uptime;getprop ro.boot.slot_suffix;getprop sys.boot_completed;getprop ro.boottime.init.mount_all.early;cat /sys/module/tb371fc_smb1396_pps/parameters/enable /sys/class/power_supply/smb1396-cp/online")
snap("mounts","cat /proc/1/mountinfo",0)
snap("kmsg","dmesg",0)
snap("init","logcat -d -b all -v monotonic -s init vold BootControlTB371FC cpustatsd BpfLoader-rs mmd_setup sensors.qti",0)
snap("services","getprop |grep -E '^\\[init.svc[.].+\\]: \\[restarting\\]$'",260)
snap("state","cat /proc/uptime;getprop sys.boot_completed;getprop init.svc.cpustatsd;getprop init.svc.traced;getprop init.svc.vendor.tb371fc_hexagonrpcd_sdsp;getprop init.svc.vendor.sensors.qti;getprop init.svc.vendor.tb371fc-bluetooth;getprop init.svc.bootanim;getprop mmd.zram.enabled;getprop mmd.setup_complete;cat /proc/swaps;getprop ro.frp.pst;readlink -f /dev/block/bootdevice/by-name/frp;bootctl is-slot-marked-successful 0",380)
