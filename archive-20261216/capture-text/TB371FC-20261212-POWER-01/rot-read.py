from gate2 import run,root,battery
from time import monotonic
t=monotonic()
d=root/"music02"/"rotread"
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
save("early.txt","dmesg | grep -E 'wait_for_file|Skipping .*during mount_all|mount_all .* --early|TB371FC_QS_CARD|TFA9894|audio.service|smb5 icl|EXT4-fs .*mounted|bootdevice/by-name'")
save("identity.txt","sha256sum /vendor/apex/com.android.hardware.audio.apex /apex/com.android.hardware.audio/bin/hw/android.hardware.audio.service-aidl.tb371fc /vendor/etc/selinux/vendor_sepolicy.cil;cat /proc/asound/pcm;getprop sys.boot_completed")

