from gate2 import run,root,battery
import json,sys
work=root/'m1-btf-01'
tag,=sys.argv[1:]
if tag=='static01':
    work=root/'m1-pmic-01'
d=work/(tag+'-live')
flight=json.loads((work/(tag+'-checked.json')).read_text())
if run('shell','cat /proc/sys/kernel/random/boot_id')!=(d/'early').read_text().splitlines()[0]:
    sys.exit('rebooted')
battery('device')
def capture(name,cmd,timeout=20):
    x=run('shell','set -eu;set -o pipefail;'+cmd,timeout=timeout)
    (d/name).open('x',encoding='utf8').write(x+'\n')
    print(name,x[:430],flush=True)
    return x
capture('status','cat /proc/uptime;getprop sys.boot_completed;getprop init.svc.cpustatsd;getprop init.svc.traced;getprop ro.boottime.init.mount_all.early;bootctl is-slot-marked-successful 0;am get-started-user-state 0;zcat /proc/config.gz |sha256sum')
capture('shell.log','logcat -d -b all -v monotonic -s cpustatsd BpfLoader-rs BootControlTB371FC vold perfetto')
capture('kmsg2','dmesg')
capture('services','getprop |grep -E "^\\[init[.]svc[.].*restarting"')
capture('boot-readback','head -c '+str(flight['bytes'])+' /dev/block/by-name/boot_a |sha256sum',45)
capture('maps','ls -lZ /sys/kernel/btf/vmlinux /sys/fs/bpf/cpustats;cat /sys/devices/system/cpu/online')
