from pathlib import Path
import importlib.util
import sys
here=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("vendor",here/"m1-vendor.py")
vendor=importlib.util.module_from_spec(spec)
spec.loader.exec_module(vendor)
vendor.base=(here/'m2-baseline-01/vendor-m2v01.img',556978176,'5b88776fee1ac6342afa254ca958f68a3e1fb4aad21fba25acd292777bec225d')
vendor.power=(here/'m2-baseline-01/services/vendor-svc01.img',556978176,'4fc63097190c886b99aa5bac27b5099c81ba9bfe5fe5bfd6bfdf6a1663018b5f')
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
