from pathlib import Path
import importlib.util
import sys
here=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("vendor",here/"m1-vendor.py")
vendor=importlib.util.module_from_spec(spec)
spec.loader.exec_module(vendor)
vendor.base=(here/'m4-venus/vendor-c207.img',563920896,'9551d4a7b6252e73447d78ace9a3cd759dcd2a661cc6ecae674ba224de8fbb45')
vendor.power=(here/'m4-venus/vendor-c208.img',564076544,'2b031db477c4e237a86e7bcb49205fbae23bcf1e48ab588729c41011a0ee9d80')
if len(sys.argv)!=2 or sys.argv[1] not in ('check','apply','rollback'):
    raise SystemExit('check|apply|rollback')
for f in [Path(__file__),here/'gate2.py',here/'m1-vendor.py',vendor.script]:
    f.read_text(encoding='ascii')
for p,n,h in [vendor.base,vendor.power]:
    if p.stat().st_size!=n or vendor.sha(p)!=h:
        raise SystemExit(str(p))
    print(p.name,n,h,flush=True)
if sys.argv[1]!='check':
    vendor.main(sys.argv[1])
