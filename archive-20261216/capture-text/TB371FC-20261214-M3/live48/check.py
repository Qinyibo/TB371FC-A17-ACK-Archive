from paths import battery,device,run,fastcheck,fast,check,b20,w24,v21,v23,b23,identity,v,here
import sys,time
from pathlib import Path
Path(__file__).read_text(encoding="ascii")
stage,op=sys.argv[1:]
if stage not in ('wlan','abi'):raise SystemExit("invalid stage")
v.base,v.power=(v21,w24) if stage=='wlan' else (w24,v23)
for image in [b20,v.base,v.power,b23]:check(*image)
if op=='pre':
    device(b20,v.base)
    run('reboot','bootloader',timeout=20)
    fastcheck()
elif op=='recovery':
    fastcheck()
    print(fast('reboot','recovery'))
    run('wait-for-recovery',timeout=90)
    v.gate()
    identity(b20,v.base)
    print(run('shell','getprop ro.twrp.version; getprop ro.boot.slot_suffix; getprop ro.product.device; df /tmp; blockdev --getsize64 /dev/block/mapper/vendor_a'))
elif op=='check':
    v.gate()
    identity(b20,v.base)
elif op=='apply':
    v.gate()
    identity(b20,v.base)
    v.main('apply')
    identity(b20,v.power)
elif op=='revert-vendor':
    v.gate()
    check(*v.power,'mapper/vendor_a')
    v.main('rollback')
    check(*v.base,'mapper/vendor_a')
elif op=='start' and stage=='wlan':
    v.gate()
    identity(b20,w24)
    t=time.monotonic()
    run('reboot',timeout=20)
    run('wait-for-device',timeout=90-(time.monotonic()-t))
    print('Android adb',time.monotonic()-t,run('shell','getprop ro.serialno;getprop ro.boot.slot_suffix;cat /proc/sys/kernel/random/boot_id /proc/uptime'))
elif op=='tofb' and stage=='abi':
    v.gate()
    identity(b20,v23)
    run('reboot','bootloader',timeout=20)
    fastcheck()
elif op=='flash-boot' and stage=='abi':
    fastcheck()
    result=fast('flash','boot_a',str(b23[0]))
    print(result)
    if result.count('OKAY')<2:raise SystemExit('missing OKAY')
else:raise SystemExit('invalid operation')
print('DONE-48',stage,op,flush=True)
