from gate2 import run,root,battery
import runpy
h=runpy.run_path("m1-kernel-gate.py")
d=root/'m2-baseline-01/services'
h["check_power"]()
h["check_file"](d/"boot-rtc01.img",40935424,'1ca442e5c344597450a581e42537362ce02c118695496217cd79b7890cad90f5','by-name/boot_a')
h["check_file"](d.parent/"vendor-m2v01.img",556978176,'5b88776fee1ac6342afa254ca958f68a3e1fb4aad21fba25acd292777bec225d','mapper/vendor_a')
h["check_file"](d/"vendor-svc01.img",556978176,'4fc63097190c886b99aa5bac27b5099c81ba9bfe5fe5bfd6bfdf6a1663018b5f')
s=run("shell","cat /proc/sys/kernel/random/boot_id /proc/uptime;getprop init.svc_debug_pid.time_daemon;top -b -n 1 -m 6 |tail -6;dmesg|grep -c IBiometricsFingerprint")
print(s,flush=True)
(d/'before-fp.log').open('x').write(s)
h["check_power"]()
run("reboot","bootloader",timeout=30)
h["fastcheck"]()
print(h['fast']("reboot","recovery"))
run("wait-for-recovery",timeout=90)
battery("recovery",True)
print(run("shell",'set -eu;getprop ro.twrp.version;getprop ro.boot.verifiedbootstate;v=$(readlink -f /dev/block/mapper/vendor_a);cat /sys/class/block/${v##*/}/dm/name;blockdev --getsize64 "$v";df /tmp;cat /proc/mounts |grep -E " /vendor | /tmp | / "'))
