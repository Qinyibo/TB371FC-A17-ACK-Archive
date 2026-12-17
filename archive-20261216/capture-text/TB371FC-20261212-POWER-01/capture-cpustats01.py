from gate2 import root,run
d=root/'music02/thermal01-services'
def get(c):return run('shell','set -eu;set -o pipefail;'+c,timeout=18)
boot=get('cat /proc/sys/kernel/random/boot_id')
assert boot==(d/'identity.txt').read_text().splitlines()[0]
rc=get('cat /system/etc/init/cpustats.rc; ls -lZ /system/etc/init/cpustats.rc /system/bin/cpustatsd;df /system/etc/init/cpustats.rc;getprop bpf.progs_loaded;getprop init.svc.cpustatsd;getprop sys.boot_completed;cat /proc/uptime')
link=get('logcat -d -b all -v monotonic -t 10000 -s cpustatsd:E init:I')
errors=[v for v in link.splitlines() if "cpustatsd:" in v or "Service 'cpustatsd'" in v]
assert errors
items=get('ls /sys/fs/bpf;ls /system/etc/bpf;cat /sys/devices/system/cpu/online')
assert get('cat /proc/sys/kernel/random/boot_id')==boot
(d/'cpustats-source.log').open('x',encoding='utf8').write('\n'.join([boot,rc,items,*errors[-25:]])+'\n')
print(rc[-224:]);print(items[:420]);print('\n'.join(errors[-3:]))
