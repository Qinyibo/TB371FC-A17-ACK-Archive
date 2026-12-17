from gate2 import run,root,battery
import runpy
h=runpy.run_path("m1-kernel-gate.py")
d=root/'m2-baseline-01/services'
h["check_power"]()
h["check_file"](root/"m4-venus/boot-venus01.img",40935424,'a064b7f77b74c4be709573f227b17849f8c16ff8fa2eb2f9462c6aede5baf240','by-name/boot_a')
h["check_file"](root/"m4-venus/vendor-c201.img",563146752,'0e922bffa27a1bd9bbe8929c2f5c44c7aac016445f478855fb93d45c7d970c6b','mapper/vendor_a')
h["check_file"](root/"m4-venus/vendor-c202.img",563146752,'470607823b75a2c9c7eb5414ea66de91df0e4dc63fd3e7253f94e19ccf5bb53a')
h["require"](run("shell","cat /sys/module/tb371fc_smb1396_pps/parameters/enable")=="N","charge pump")
s=run("shell","cat /proc/sys/kernel/random/boot_id /proc/uptime;service list|grep IComponentStore")
print(s,flush=True)
(d/'before-c202.log').open('x').write(s)
h["check_power"]()
run("reboot","bootloader",timeout=30)
h["fastcheck"]()
print(h['fast']("reboot","recovery"))
run("wait-for-recovery",timeout=90)
battery("recovery",True)
print(run("shell",'set -eu;getprop ro.twrp.version;getprop ro.boot.verifiedbootstate;v=$(readlink -f /dev/block/mapper/vendor_a);cat /sys/class/block/${v##*/}/dm/name;blockdev --getsize64 "$v";df /tmp;cat /proc/mounts |grep -E " /vendor | /tmp | / "'))
