from gate2 import run,battery
import sys
assert __debug__
battery('recovery')
info=run('shell','set -eu;getprop ro.product.device;getprop ro.boot.verifiedbootstate;getprop ro.twrp.version;getprop ro.boot.slot_suffix;dev=/dev/block/mapper/vendor_a;node=$(readlink -f "$dev");echo "$node";cat /sys/class/block/${node##*/}/dm/name;blockdev --getsize64 "$dev";cat /sys/class/block/${node##*/}/dev')
print(info)
dev,color,twrp,slot,path,name,size,mm=info.splitlines()
assert dev.lower()=='tb371fc' and color=='orange' and twrp and slot=='_a' and name=='vendor_a' and size=='580661248'
assert not [x for x in run('shell','cat /proc/self/mountinfo').splitlines() if x.split()[2]==mm]
print('target unmounted')
n=int(sys.argv[1])
value=run('shell',f'set -eu;set -o pipefail;head -c {n} /dev/block/mapper/vendor_a |sha256sum',timeout=55)
print('prior',value)
assert value.split()[0]==sys.argv[2]
a,b,c=battery('recovery',True)
assert a>=25 and b>=3650000
