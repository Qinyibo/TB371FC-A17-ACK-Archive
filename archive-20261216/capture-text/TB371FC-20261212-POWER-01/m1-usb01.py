from pathlib import Path
import importlib.util
import sys
here=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("vendor",here/"m1-vendor.py")
vendor=importlib.util.module_from_spec(spec)
spec.loader.exec_module(vendor)
vendor.base=(here/'boot-control/vendor-bootctl.img',555274240,'735cfc248d6a6b80068319d32c23c94845825324cbdad0777e7aa03a18c9917c')
vendor.power=(here/'m1-svc-audit/vendor-usb01.img',556662784,'4cb83a37125a94c56c31a08ca86378552d1b35e3e9262b6fd4684a76dcbfa573')
if len(sys.argv)!=2:raise SystemExit('check|apply|rollback')
for f in [Path(__file__),here/'gate2.py',here/'m1-vendor.py',vendor.script]:
    f.read_text(encoding='ascii')
for p,n,h in [vendor.base,vendor.power]:
    if p.stat().st_size!=n or vendor.sha(p)!=h:raise SystemExit(str(p))
    print(p.name,n,h,flush=True)
if sys.argv[1]!='check':
    vendor.main(sys.argv[1])
