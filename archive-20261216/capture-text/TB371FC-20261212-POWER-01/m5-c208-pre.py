from gate2 import run,root,battery
import runpy
h=runpy.run_path("m1-kernel-gate.py")
d=root/'m2-baseline-01/services'
h["check_power"]()
h["check_file"](root/"m4-venus/boot-venus01.img",40935424,'a064b7f77b74c4be709573f227b17849f8c16ff8fa2eb2f9462c6aede5baf240','by-name/boot_a')
h["check_file"](root/"m4-venus/vendor-c207.img",563920896,'9551d4a7b6252e73447d78ace9a3cd759dcd2a661cc6ecae674ba224de8fbb45','mapper/vendor_a')
h["check_file"](root/"m4-venus/vendor-c208.img",564076544,'2b031db477c4e237a86e7bcb49205fbae23bcf1e48ab588729c41011a0ee9d80')
h["require"](run("shell","cat /sys/module/tb371fc_smb1396_pps/parameters/enable")=="N","charge pump")
s=run("shell","cat /proc/sys/kernel/random/boot_id /proc/uptime;service list|grep IComponentStore")
print(s,flush=True)
(d/'before-c208.log').open('x').write(s)
h["check_power"]()
run("reboot","bootloader",timeout=30)
h["fastcheck"]()
print(h['fast']("reboot","recovery"))
run("wait-for-recovery",timeout=90)
battery("recovery",True)
print(run("shell",'set -eu;getprop ro.twrp.version;getprop ro.boot.verifiedbootstate;v=$(readlink -f /dev/block/mapper/vendor_a);cat /sys/class/block/${v##*/}/dm/name;blockdev --getsize64 "$v";df /tmp;cat /proc/mounts |grep -E " /vendor | /tmp | / "'))
