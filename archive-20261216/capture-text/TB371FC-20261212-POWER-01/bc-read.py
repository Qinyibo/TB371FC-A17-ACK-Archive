from gate2 import run,root,battery
from time import monotonic
t=monotonic()
d=root/"boot-control"
run('wait-for-device',timeout=155)
print("Android USB in",round(monotonic()-t,1))
battery('device')
def save(name,cmd):
    value=run("shell","set -eu;set -o pipefail;"+cmd,timeout=20)
    (d/name).open("x",encoding="utf8").write(value+"\n")
    print(name,len(value),value[-390:])
save("initial.txt", """cat /proc/uptime
getprop sys.boot_completed
cat /sys/class/typec/port0/power_operation_mode
cat /sys/class/power_supply/smb1396-cp/online
test "$(cat /sys/class/typec/port0/power_operation_mode)" = default
test "$(cat /sys/class/power_supply/smb1396-cp/online)" = 0
cd /sys/module/tb371fc_smb1396_pps/parameters
cat enable
echo N > enable
cat enable
test "$(cat enable)" = N""")
save("boot-early.txt", """dmesg |grep -iE 'bootctrl|BootControl|boot-tb371fc|update_verifier|boot-hal|mount_all .* --early|bootdevice/by-name'""")
save("service.txt", """service list |grep android.hardware.boot
getprop init.svc.vendor.boot-tb371fc
getprop init.svc.update_verifier
getprop sys.boot_completed
sha256sum /vendor/bin/hw/android.hardware.boot-service.tb371fc
ps -AZ |grep boot-service""")
