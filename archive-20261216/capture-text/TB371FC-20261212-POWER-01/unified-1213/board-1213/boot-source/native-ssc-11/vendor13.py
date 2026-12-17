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
v.base=(root/'m4-venus/vendor-c208.img',564076544,'2b031db477c4e237a86e7bcb49205fbae23bcf1e48ab588729c41011a0ee9d80')
v.power=(here/'vendor-a17-13.raw',102858752,'e61e92bf6eade224f635ba42bb9c1bed77a41443bfedea4458f8a29a32fcf8b6')
boot=(root/'unified-1213/boot-unified06.img',40525824,'58f5f9df3c1f60c34f3640c7d8504c53164e28269866b0f6702ead84dfc8a978')
for f in [Path(__file__),root/'m1-kernel-gate.py',root/'gate2.py',root/'m1-vendor.py',v.script]:
    f.read_text(encoding='ascii')
op,=sys.argv[1:]
if op not in ('check','pre','apply','rollback'):
    raise SystemExit('check|pre|apply|rollback')
if op in ('check','pre'):
    g['check_power']()
    g['check_file'](*boot,'by-name/boot_a')
    g['check_file'](*v.base,'mapper/vendor_a')
    g['check_file'](*v.power)
    print(run('shell','cat /proc/sys/kernel/random/boot_id; getprop ro.product.device; getprop ro.boot.verifiedbootstate; getprop ro.boot.slot_suffix'))
    if op=='pre':
        run('reboot','bootloader',timeout=30)
        g['fastcheck']()
        print(g['fast']('reboot','recovery'),flush=True)
        run('wait-for-recovery',timeout=90)
        v.gate()
        print(run('shell','getprop ro.twrp.version;df /tmp;blockdev --getsize64 /dev/block/mapper/vendor_a'))
else:
    v.gate()
    g['check_file'](*boot,'by-name/boot_a')
    v.main(op)
