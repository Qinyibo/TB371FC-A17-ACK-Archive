from gate2 import run,battery,root
from datetime import datetime
d=root/'boot-control'/datetime.now().strftime('check-%H%M%S')
d.mkdir()
run('wait-for-device',timeout=185)
battery('device')
for f,s in [('info','cat /proc/uptime /proc/sys/kernel/random/boot_id;getprop sys.boot_completed;getprop ro.boot.slot_suffix;getprop ro.boot.bootreason;getprop init.svc.update_verifier;getprop init.svc.bootanim;cat /sys/class/typec/port0/power_operation_mode /sys/class/power_supply/smb1396-cp/online /sys/module/tb371fc_smb1396_pps/parameters/enable;ls -l /sys/fs/pstore;pidof system_server;echo pidof_rc=$?;service list | grep IBootControl;echo service_rc=$?;cat /sys/class/power_supply/mm8013/capacity'),('k','dmesg'),('logs','logcat -d -b all -v monotonic -s BootControlTB371FC update_verifier bootctl update_engine vold init |grep -iE "slot|verifier|bootcontrol|checkpoint|reboot|fatal|shutdown" |tail -65;echo logs_rc=$?'),('dmesg','dmesg |grep -iE "verifier|bootctrl|BootControl|boot-tb371fc|reboot|shutdown|panic|watchdog|bootdevice|reset reason" |tail -60'),('crash','logcat -b crash -d -t 35')]:
    v=run('shell','set -o pipefail;'+s,timeout=12)
    (d/f).write_text(v,encoding='utf8')
    print(d.name,f,v[-480:])
