import runpy
from gate2 import run,battery
h=runpy.run_path('m1-kernel-gate.py')
h["fastcheck"]()
print(h['fast']('reboot','recovery'))
run('wait-for-recovery',timeout=90)
battery('recovery',True)
print(run('shell','set -eu; set -o pipefail;getprop ro.twrp.version;getprop ro.boot.verifiedbootstate;v=$(readlink -f /dev/block/mapper/vendor_a);cat /sys/class/block/${v##*/}/dm/name;blockdev --getsize64 "$v";df /tmp;cat /proc/mounts|grep -E " /vendor | /tmp | / ";head -c 563146752 "$v"|sha256sum',timeout=35))
battery('recovery',True)
