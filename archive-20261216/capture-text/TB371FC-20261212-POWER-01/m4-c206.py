from pathlib import Path
import importlib.util
import sys
here=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("vendor",here/"m1-vendor.py")
vendor=importlib.util.module_from_spec(spec)
spec.loader.exec_module(vendor)
vendor.base=(here/'m4-venus/vendor-c205.img',563146752,'53645e3d02cf64ff04dd301c52e717d2974396503ea163757b4b1e35ad25533a')
vendor.power=(here/'m4-venus/vendor-c206.img',563068928,'610aca952ab127d3611e890abe76e46ecbbccabb123e29cdc069258021f429a1')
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
