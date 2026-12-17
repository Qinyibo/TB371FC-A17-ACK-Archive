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
v.prior=(here/'vendor-a17-14.raw',102858752,'3ffc200b81d07955ca831f9fe5f5a9f64c30b21ab3ed08dc2beb2efe8afa0377')
boot=(root/'unified-1213/boot-unified06.img',40525824,'58f5f9df3c1f60c34f3640c7d8504c53164e28269866b0f6702ead84dfc8a978')
for f in [Path(__file__),root/'m1-kernel-gate.py',root/'gate2.py',root/'m1-vendor.py',v.script]:
    f.read_text(encoding='ascii')
v.power=(here/'vendor-a17-15.raw',102862848,'b5ba52fdeaa57a2e2a31641e090831710594a2b89c4c30cb2c3d47d65bbe9663')
op,=sys.argv[1:]
if op not in ('check','apply','rollback'):raise SystemExit("check|apply|rollback")
v.gate()
g['check_file'](*boot,'by-name/boot_a')
g['check_file'](*v.base)
g['check_file'](*v.power)
if op in ('check','apply'):
    g['check_file'](*v.prior,'mapper/vendor_a')
    v.base=v.prior
if op=='check':
    print(run('shell','getprop ro.boot.slot_suffix;getprop ro.product.device;getprop ro.boot.verifiedbootstate;getprop ro.twrp.version;df /tmp;blockdev --getsize64 /dev/block/mapper/vendor_a'))
v.main(op)
