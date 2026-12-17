from gate2 import run,root,battery
import runpy
h=runpy.run_path("m1-kernel-gate.py")
d=root/'m2-baseline-01/services'
h["check_power"]()
h["check_file"](d/"boot-rtc01.img",40935424,'1ca442e5c344597450a581e42537362ce02c118695496217cd79b7890cad90f5','by-name/boot_a')
h["check_file"](d/"vendor-svc02.img",555421696,'81b0b4b2e405600ec1ca423bfe0c868a8800fd9a3168d332dfb71d0ea0db68f9','mapper/vendor_a')
h["check_file"](d/"vendor-svc03.img",555429888,'86f1ade28bd4784348a87ee731b2a9ddb9a63527c396226954e7400c8bc78944')
s=run("shell","cat /proc/sys/kernel/random/boot_id /proc/uptime;getprop init.svc_debug_pid.time_daemon;top -b -n 1 -m 6 |tail -6;dmesg|grep -c IDrmFactory/widevine")
print(s,flush=True)
(d/'before-vnd.log').open('x').write(s)
h["check_power"]()
run("reboot","bootloader",timeout=30)
h["fastcheck"]()
print(h['fast']("reboot","recovery"))
run("wait-for-recovery",timeout=90)
battery("recovery",True)
print(run("shell",'set -eu;getprop ro.twrp.version;getprop ro.boot.verifiedbootstate;v=$(readlink -f /dev/block/mapper/vendor_a);cat /sys/class/block/${v##*/}/dm/name;blockdev --getsize64 "$v";df /tmp;cat /proc/mounts |grep -E " /vendor | /tmp | / "'))
