from gate2 import root,battery,run
import hashlib
import sys

old=('mm8013-original.ko','42916f1b8cceb1cfc358f4df831fab64c08b96af5d3fca23f9b99b17ada8213d','a1d0ca95ee769dfe47119dd6ec6ad61200e03176')
new=('mm8013.ko','f6b51aac4799f107fffb02476724d76c264f90119836f5f292980c60e4620bad','7a61e47f7caa7bbb2087ccbf918de84f3c0cb6d0')
src,dst={'apply':(old,new),'rollback':(new,old)}[sys.argv[1]]
notes='od -An -tx1 /sys/module/mm8013/notes/.note.gnu.build-id'
def build_id():
    return ''.join(run('shell',notes).split())[-40:]
battery('device',True)
if build_id()!=src[2]: sys.exit('wrong module')
for filename,sha,_ in (src,dst):
    path=root/filename
    if hashlib.sha256(path.read_bytes()).hexdigest()!=sha:sys.exit('Digest mismatch')
    battery('device',True)
    print(run('push',str(path),'/dev/tb-power-'+filename))
    if run('shell','sha256sum /dev/tb-power-'+filename).split()[0]!=sha:sys.exit('RAM staging mismatch')

battery('device',True)
cmd="""set -eu
test "$(cat /sys/module/mm8013/refcnt)" = 0
test "$(cat /sys/class/power_supply/mm8013/capacity)" -ge 5
test "$(cat /sys/class/power_supply/mm8013/voltage_now)" -ge 3550000
test "$(getprop init.svc.health-hal-2-1)" = running
rmmod mm8013
if ! insmod /dev/tb-power-%s; then
    echo "Load failed. Restoring original module" >&2
    insmod /dev/tb-power-%s
    exit 1
fi
cat /sys/class/power_supply/mm8013/uevent
"""%(dst[0],src[0])
print(run('shell',cmd))
battery('device')
if build_id()!=dst[2]:sys.exit('wrong running module')
print('build-id',dst[2])
