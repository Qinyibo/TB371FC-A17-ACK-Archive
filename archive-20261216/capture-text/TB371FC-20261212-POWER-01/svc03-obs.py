from gate2 import run,root
import sys
d=root/'m2-baseline-01/services'
s=run('shell',r"""set -eu
set -o pipefail
cat /proc/sys/kernel/random/boot_id /proc/uptime
getprop sys.boot_completed
getprop ro.boottime.init.mount_all.early
bootctl is-slot-marked-successful 0
am get-started-user-state 0
cat /sys/class/power_supply/mm8013/{capacity,voltage_now,current_now}
for n in time_daemon vndservicemanager vendor.capabilityconfigstore;do
    echo "$n" "$(getprop init.svc.$n)" "$(getprop init.svc_debug_pid.$n)"
done
getprop |grep restarting
dmesg|awk '/IDrmFactory.*widevine/{n++} /IDrmFactory.*wfdhdcp/{d++} /IBiometricsFingerprint/{f++} END{print "widevine",n+0,"wfd",d+0,"finger",f+0}'
date -u
""")
print(s)
(d/sys.argv[1]).open('x').write(s+'\n')
