from pathlib import Path
import importlib.util
import sys
here=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("vendor",here/"m1-vendor.py")
vendor=importlib.util.module_from_spec(spec)
spec.loader.exec_module(vendor)
vendor.base=(here/'music02/vendor-rot.img',554713088,'aca5fffa0a1d5e97d0a90dc466e70d5b0eb6b6dbdfa4b3df4a18a6d43196683d')
vendor.power=(here/'boot-control/vendor-bootctl.img',555274240,'735cfc248d6a6b80068319d32c23c94845825324cbdad0777e7aa03a18c9917c')
if len(sys.argv)!=2:raise SystemExit('check|apply|rollback')
if sys.argv[1]=='check':
    for path,size,digest in [vendor.base,vendor.power]:
        if path.stat().st_size!=size or vendor.sha(path)!=digest:raise SystemExit(str(path))
        print(path.name,size,digest)
    for f in [Path(__file__),here/'gate2.py',here/'m1-vendor.py',vendor.script]:
        f.read_text(encoding='ascii')
    print('M1 AIDL and rotation rollback OK, ASCII OK')
else:
    vendor.main(sys.argv[1])

