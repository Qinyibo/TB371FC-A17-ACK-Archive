from pathlib import Path
import importlib.util
import sys
here=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("vendor",here/"m1-vendor.py")
vendor=importlib.util.module_from_spec(spec)
spec.loader.exec_module(vendor)
vendor.base=(here/'m4-venus/vendor-c201.img',563146752,'0e922bffa27a1bd9bbe8929c2f5c44c7aac016445f478855fb93d45c7d970c6b')
vendor.power=(here/'m4-venus/vendor-c202.img',563146752,'470607823b75a2c9c7eb5414ea66de91df0e4dc63fd3e7253f94e19ccf5bb53a')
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
