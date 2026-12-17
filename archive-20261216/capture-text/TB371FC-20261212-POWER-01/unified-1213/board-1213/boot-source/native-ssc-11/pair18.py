from pathlib import Path
import sys,runpy,importlib.util,time,re
here=Path(__file__).resolve().parent
root=here.parents[3]
sys.path.insert(0,str(root))
from gate2 import run,battery
g=runpy.run_path(str(root/'m1-kernel-gate.py'))
spec=importlib.util.spec_from_file_location('vendor',root/'m1-vendor.py')
v=importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)
v.base=(here/'vendor-a17-17.raw',102862848,'a77373df98bd423ca12c750e7f4cf30a4948e616d6cc4ec747a078ed9fc956a3')
v.power=(here/'vendor-a17-18.raw',102887424,'5c30202c4e01263b7217597d42c5c7e041870c4b1f7e0d7806b86b80a7e82c55')
prev=(here/'boot-native16.img',40525824,'311eaf3deb97f5fdd153db1e722ceaa49603e8d40858c255cbf1649fea5f36f8')
boot=(here/'boot-pas18.img',31338496,'5eb0b11cbcd350b09cb5b05e204bf75105232670b6e33879ccb3a8a6759c7b3b')
for f in [Path(__file__),root/'m1-kernel-gate.py',root/'gate2.py',root/'m1-vendor.py',v.script]:
    f.read_text(encoding='ascii')
check=g['check_file']
fast,fastcheck=g['fast'],g['fastcheck']
op,=sys.argv[1:]
if op not in ('pre','check','apply','verify','rollback-vendor','rollback-boot','boot'):raise SystemExit('invalid phase')
for image in [prev,boot,v.base,v.power]:check(*image)
if op=='pre':
    s,uv,_=battery('device')
    if s<10 or uv<3650000: raise SystemExit('power')
    state=run('shell','getprop sys.boot_completed;getprop ro.boot.verifiedbootstate;getprop ro.boot.slot_suffix;bootctl is-slot-marked-successful 0')
    if state.split()!=['1','orange','_a','1']:raise SystemExit(state)
    check(*prev,'by-name/boot_a')
    check(*v.base,'mapper/vendor_a')
    run('reboot','bootloader',timeout=20)
    fastcheck()
    print(fast('reboot','recovery'),flush=True)
    run('wait-for-recovery',timeout=90)
    op='check'
if op in ('check','apply'):
    v.gate()
    check(*prev,'by-name/boot_a')
    check(*v.base,'mapper/vendor_a')
    print(run('shell','getprop ro.boot.slot_suffix;getprop ro.product.device;getprop ro.boot.verifiedbootstate;getprop ro.twrp.version;df /tmp;blockdev --getsize64 /dev/block/mapper/vendor_a'))
    if op=='apply':
        v.main('apply')
        check(*v.power,'mapper/vendor_a')
        v.gate()
        run('reboot','bootloader',timeout=20)
        fastcheck()
        print(fast('flash','boot_a',str(boot[0])))
elif op=='boot':
    output=fast('getvar','all')
    for key,value in {'serialno':'TB371FC-UNIT-A','product':'spinel','is-userspace':'no','current-slot':'a','unlocked':'yes','slot-unbootable:a':'no','slot-successful:a':'no','slot-retry-count:a':'7','battery-soc-ok':'yes'}.items():
        if re.findall(r'^\(bootloader\) '+re.escape(key)+r':\s*(\S+)',output,re.M)!=[value]:raise SystemExit(key)
    if int(re.search(r'battery-voltage:\s*(\d+)',output).group(1))<3650:raise SystemExit('battery')
    t=time.monotonic()
    print(fast('reboot'))
    run('wait-for-device',timeout=90-(time.monotonic()-t))
    print('attached',time.monotonic()-t)
    print(run('shell','getprop ro.boot.slot_suffix;getprop sys.use_memfd;getprop dalvik.vm.heapsize;getprop ro.zygote;cat /proc/uptime;getprop sys.boot_completed;cat /proc/asound/pcm'))
elif op=='verify':
    battery('device')
    check(*boot,'by-name/boot_a')
    check(*v.power,'mapper/vendor_a')
elif op=='rollback-vendor':
    v.gate()
    check(*boot,'by-name/boot_a')
    v.main('rollback')
    check(*v.base,'mapper/vendor_a')
    run('reboot','bootloader',timeout=20)
elif op=='rollback-boot':
    text=fast('getvar','all')
    for key,value in {'serialno':'TB371FC-UNIT-A','product':'spinel','is-userspace':'no','current-slot':'a','unlocked':'yes','slot-unbootable:a':'no','battery-soc-ok':'yes'}.items():
        if re.findall(r'^\(bootloader\) '+re.escape(key)+r':\s*(\S+)',text,re.M)!=[value]:raise SystemExit(key)
    if int(re.search(r'battery-voltage:\s*(\d+)',text).group(1))<3650:raise SystemExit('battery')
    print(fast('flash','boot_a',str(prev[0])))
