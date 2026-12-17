import runpy,sys,time
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parents[3]
sys.path.insert(0,str(root))
from gate2 import run,battery
gate=runpy.run_path(str(root/'m1-kernel-gate.py'))
check=gate['check_file']
fast,fastcheck=gate['fast'],gate['fastcheck']
previous=(root/'unified-1213/boot-unified06.img',40525824,'58f5f9df3c1f60c34f3640c7d8504c53164e28269866b0f6702ead84dfc8a978')
candidate=(here/'boot-native16.img',40525824,'311eaf3deb97f5fdd153db1e722ceaa49603e8d40858c255cbf1649fea5f36f8')
vendor=(here/'vendor-a17-15.raw',102862848,'b5ba52fdeaa57a2e2a31641e090831710594a2b89c4c30cb2c3d47d65bbe9663')
op,=sys.argv[1:]
if op in ('pre','inspect'):
    s,v,_=battery('device')
    if s<10 or v<3650000: raise SystemExit("power")
    state=run('shell','getprop sys.boot_completed;getprop ro.boot.verifiedbootstate;getprop ro.boot.slot_suffix;bootctl is-slot-marked-successful 0;cat /sys/class/typec/port0/power_operation_mode /sys/class/power_supply/smb1396-cp/online')
    print(state)
    if state.split()!=['1','orange','_a','1','default','0']: raise SystemExit("wrong boot state")
    check(*previous,'by-name/boot_a')
    check(*vendor,'mapper/vendor_a')
    check(*candidate)
    if op=='pre':
        run('reboot','bootloader',timeout=20)
        fastcheck()
elif op=='flash':
    for f in (previous,candidate,vendor):check(*f)
    fastcheck()
    print(fast('flash','boot_a',str(candidate[0])))
elif op=='boot':
    # Freshly flashed boot_a awaits IBootControl acknowledgement.
    import re
    output=fast('getvar','all')
    for key,value in {'serialno':'TB371FC-UNIT-A','product':'spinel','is-userspace':'no','current-slot':'a','unlocked':'yes','slot-unbootable:a':'no','slot-successful:a':'no','slot-retry-count:a':'7','battery-soc-ok':'yes'}.items():
        if re.findall(r'^\(bootloader\) '+re.escape(key)+r':\s*(\S+)',output,re.M)!=[value]:raise SystemExit(key)
    if int(re.search(r'battery-voltage:\s*(\d+)',output).group(1))<3650:raise SystemExit('battery')
    t=time.monotonic()
    print(fast('reboot'))
    run('wait-for-device',timeout=90-(time.monotonic()-t))
    print('attached',time.monotonic()-t)
    print(run('shell','getprop ro.boot.slot_suffix; getprop sys.use_memfd; getprop dalvik.vm.heapsize; getprop ro.zygote; cat /proc/uptime; getprop sys.boot_completed'))
    print(run('shell','logcat -d -b all -v monotonic -s init | grep -E "Copied ramdisk prop|build.prop|sys.use_memfd" | head -18'))
else: raise SystemExit("unexpected op")
