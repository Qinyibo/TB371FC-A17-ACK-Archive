from gate2 import run,root
import sys
d=root/'m2-baseline-01/services'
s=run('shell',r"""set -eu
set -o pipefail
cat /proc/sys/kernel/random/boot_id /proc/uptime
getprop sys.boot_completed
getprop init.svc_debug_pid.time_daemon
getprop ro.boottime.init.mount_all.early
cat /sys/class/power_supply/mm8013/{capacity,voltage_now,current_now}
cmd package list features | awk '/android.hardware.fingerprint/{n++}END{print "FP declared:",n+0}'
dmesg | awk '/IBiometricsFingerprint/{a++} /ctl.interface_start/{b++} /IDrmFactory\/wfdhdcp/{c++} END{print "fingerprint requests",a+0,"total",b+0,"wfd",c+0}'
getconf CLK_TCK
for name in hwservicemanager system_server init logd;do
    p=$(pidof "$name")
    if [ "$name" = init ];then p=1;fi
    awk '{print $2,$1,$14+$15,$22}' /proc/$p/stat
done
getprop |grep restarting
service list |grep -E "audio.core.IModule/default|audio.effect.IFactory/default|IBootControl/default"
cat /sys/class/net/wlan0/operstate
date -u
""")
print(s)
(d/sys.argv[1]).open('x').write(s+'\n')
