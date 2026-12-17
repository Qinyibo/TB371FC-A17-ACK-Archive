"""Compare vold disk patterns in the tablet's own libfs_mgr and libc, no mount."""
from pathlib import Path
import hashlib, re, sys, subprocess as sp

adb=[sys.argv[1],"-s","TB371FC-UNIT-A"]
def shell(cmd):
    return sp.check_output(adb+["shell","-T","set -e; "+cmd],text=True,timeout=10).strip()
def check(s):
    if not s: raise RuntimeError("device or input mismatch")
def sha(f):
    return shell("sha256sum "+f).split()[0]
panel="cat /sys/class/drm/card0-DSI-1/dpms"
check(shell("getprop ro.serialno")=="TB371FC-UNIT-A" and shell("getprop ro.product.device")=="tb371fc")
check(shell("getprop sys.boot_completed")=="1" and shell(panel)=="Off")
check(shell('grep "^tmpfs /dev tmpfs rw," /proc/mounts').startswith("tmpfs /dev tmpfs rw,"))
check(sha("/system/lib64/libfs_mgr.so")=="fc8eb5789ecd736bc608dacac976a046969763312877f74c15caf569f9057a37")
check(sha("/system/lib64/libc++.so")=="c2b72fa9b5c3dd375e331439ce78276836a758a942632f27d766533365fd6f8f")
orig=sha("/vendor/etc/fstab.tb371fc")
check(orig=="4718200510ad58917498d223cf7a2985ff80ee09673c4f74a491f5b2a01500bc")
files={"fstab-check":"0d737eb29b55649c18ddbc75aeb9973de77149eae6a6be5a6a1d6cf76654e0b6",
       "fstab.candidate":"06a22852e4e62e0031eecec0fd8fcc939ff890834f652c82307146a67ce5ecff"}
for f,h in files.items():check(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h)
boot=shell("cat /proc/sys/kernel/random/boot_id")
vold=shell("pidof vold")
print("boot",boot,"vold",vold,flush=True)
work=shell("mktemp -d /dev/tb371fc-fstab.XXXXXXXX")
check(re.fullmatch(r"/dev/tb371fc-fstab\.[a-zA-Z0-9]{8}",work))
try:
    for f,h in files.items():
        sp.run(adb+["push",f,work+"/"+f],check=True,timeout=10)
        check(sha(work+"/"+f)==h)
    shell("chmod 700 "+work+"/fstab-check")
    print(shell("timeout 5 "+work+"/fstab-check "+work+"/fstab.candidate"))
finally:
    shell("cd "+work+"; rm -f ./fstab-check ./fstab.candidate;cd /;rmdir "+work+";test ! -e "+work)
    check(sha("/vendor/etc/fstab.tb371fc")==orig and shell(panel)=="Off")
    check(shell("pidof vold")==vold and shell("cat /proc/sys/kernel/random/boot_id")==boot)
    print("temp removed; original fstab",orig,"unchanged, same vold PID, DPMS Off")
