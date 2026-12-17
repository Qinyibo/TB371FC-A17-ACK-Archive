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
v.base=(here/'vendor-a17-18.raw',102887424,'5c30202c4e01263b7217597d42c5c7e041870c4b1f7e0d7806b86b80a7e82c55')
v.power=(here/'vendor-a17-21.raw',105164800,'7bee1e31878baf7cc16d9cfa40b0a8cc7e0e6711b50485fba96e1fb91e6829a3')
boot=(here/'boot-afe20.img',31338496,'565217dcfd7585098814e79d49db6c3afa0b2728a502f0547663f12a872b5f59')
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
