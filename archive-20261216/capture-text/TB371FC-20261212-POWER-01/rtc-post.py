from gate2 import run,root
import runpy,time,sys
h=runpy.run_path('m1-kernel-gate.py')
d=root/'m2-baseline-01/services/rtc-live'
h['check_file'](d.parent/'boot-rtc01.img',40935424,'1ca442e5c344597450a581e42537362ce02c118695496217cd79b7890cad90f5','by-name/boot_a')
h['check_power']()
a=run("shell","""set -eu
cat /proc/sys/kernel/random/boot_id /proc/uptime
getprop init.svc.time_daemon
getprop init.svc_debug_pid.time_daemon
cat /sys/class/rtc/rtc0/{name,date,time,since_epoch,hctosys}
ls -lZ /dev/rtc0
date -u
cat /proc/driver/rtc
getprop ro.boottime.init.modules
getprop ro.boottime.init.mount_all.early
getprop init.svc.cpustatsd
cat /sys/class/power_supply/mm8013/{capacity,voltage_now,current_now}
""")
print(a)
(d/sys.argv[1]).open("x").write(a+"\n")
