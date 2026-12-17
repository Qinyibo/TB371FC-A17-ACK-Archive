from gate2 import root, run
from time import monotonic
import sys
d=root/'pd2'/sys.argv[1]
d.mkdir()
t=monotonic()
run("wait-for-device",timeout=160)
print("adb",round(monotonic()-t,1))
for name,cmd in [('dmesg','dmesg'),('events','logcat -b events -d -s boot_progress_enable_screen:I boot_progress_start:I boot_progress_ams_ready:I'),('boot','logcat -b all -d -s update_verifier:I BootControl:I bootctl:I update_engine:I vold:W init:I'),('time','getprop | grep -E "boottime|slot_suffix|sys.boot_completed";cat /proc/uptime'),('bootsha','head -c 61394944 /dev/block/by-name/boot_a |sha256sum')]:
    out=run('shell',cmd,timeout=35)
    (d/(name+'.txt')).write_text(out,encoding='utf8')
    print(name,len(out),out[-115:])

