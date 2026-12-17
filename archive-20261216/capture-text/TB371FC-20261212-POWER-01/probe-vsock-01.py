from gate2 import run, battery, root
import hashlib
log=root/'m1-btf-01'
soc,uv,ua=battery('device')
if soc<10 or uv<3650000:
    raise SystemExit('power')
ko=log/'vsock.ko'
digest='3c0eebe92bdc296e60c3fcc45e1d4840c92cbe49d026bae80611592681158bb1'
if hashlib.sha256(ko.read_bytes()).hexdigest()!=digest:
    raise SystemExit('invalid module')
dst='/dev/tb371fc-vsock-3c0eebe9.ko'
print(run('shell','set -eu;test "$(id -u)" = 0;test "$(uname -r)" = 6.18.65-tb371fc-android16-firststage;test "$(cat /proc/sys/kernel/random/boot_id)" = df3ee2c4-7415-42c1-b6b8-01ba4d0af513;test "$(getprop init.svc.traced)" = restarting;test ! -e /sys/module/vsock;test ! -e '+dst+';grep " /dev tmpfs " /proc/mounts;cat /proc/uptime'))
print(run('push',str(ko),dst))
try:
    if run('shell','sha256sum '+dst).split()[0]!=digest:
        raise SystemExit('RAM hash')
    print(run('shell','set -eu;insmod '+dst+';grep "^vsock " /proc/modules;cat /proc/uptime'))
finally:
    run('shell','rm '+dst)
