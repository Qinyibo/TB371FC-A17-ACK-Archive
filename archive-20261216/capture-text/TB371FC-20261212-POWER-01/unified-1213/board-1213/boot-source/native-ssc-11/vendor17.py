from pathlib import Path
import sys,runpy,importlib.util
here=Path(__file__).resolve().parent
root=here.parents[3]
sys.path.insert(0,str(root))
from gate2 import run,battery
g=runpy.run_path(str(root/'m1-kernel-gate.py'))
spec=importlib.util.spec_from_file_location('vendor',root/'m1-vendor.py')
v=importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)
v.base=(here/'vendor-a17-15.raw',102862848,'b5ba52fdeaa57a2e2a31641e090831710594a2b89c4c30cb2c3d47d65bbe9663')
v.power=(here/'vendor-a17-17.raw',102862848,'a77373df98bd423ca12c750e7f4cf30a4948e616d6cc4ec747a078ed9fc956a3')
boot=(here/'boot-native16.img',40525824,'311eaf3deb97f5fdd153db1e722ceaa49603e8d40858c255cbf1649fea5f36f8')
for f in [Path(__file__),root/'m1-kernel-gate.py',root/'gate2.py',root/'m1-vendor.py',v.script]:
    f.read_text(encoding='ascii')
op,=sys.argv[1:]
if op not in ('pre','check','apply','rollback'): raise SystemExit("pre|check|apply|rollback")
if op=='pre':
    s,uv,_=battery('device')
    if s<10 or uv<3650000: raise SystemExit('power')
    state=run('shell','getprop sys.boot_completed;getprop ro.boot.verifiedbootstate;getprop ro.boot.slot_suffix;bootctl is-slot-marked-successful 0')
    if state.split()!=['1','orange','_a','1']:raise SystemExit(state)
    g['check_file'](*boot,'by-name/boot_a')
    g['check_file'](*v.base,'mapper/vendor_a')
    g['check_file'](*v.power)
    run('reboot','bootloader',timeout=20)
    g['fastcheck']()
    print(g['fast']('reboot','recovery'),flush=True)
    run('wait-for-recovery',timeout=90)
    op='check'
v.gate()
g['check_file'](*boot,'by-name/boot_a')
if op=='check':
    g['check_file'](*v.base,'mapper/vendor_a')
    print(run('shell','getprop ro.boot.slot_suffix;getprop ro.product.device;getprop ro.boot.verifiedbootstate;getprop ro.twrp.version;df /tmp;blockdev --getsize64 /dev/block/mapper/vendor_a'))
v.main(op)
