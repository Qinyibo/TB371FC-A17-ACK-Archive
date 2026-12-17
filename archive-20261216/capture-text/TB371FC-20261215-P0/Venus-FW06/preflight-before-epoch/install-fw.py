from pathlib import Path
import os,hashlib,shutil
src=Path(os.environ['P'])/'venus-encode-01/firmware-check'
pins=Path(os.environ['B'])/'migration/first-stage/firmware.sha256'
expected={'vendor/'+p[4:]:h for h,p in map(str.split,pins.read_text().splitlines()) if p.startswith('lib/firmware/qcom/tb371fc/venus.')}
assert len(expected)==11
entries=[s.split(':') for s in (src/'copies.txt').read_text().splitlines() if '/venus.' in s]
assert len(entries)==len(expected) and set(d for f,d in entries)==expected.keys()
d=Path('vendor/firmware/qcom/tb371fc')
shutil.copytree(d.parent/'sm8250',d,ignore=lambda directory,files:files)
ref=d.parent/'sm8250/adsp.mdt'
l=os.getxattr(ref,"security.selinux")
assert l.rstrip(b"\0")==b"u:object_r:vendor_firmware_file:s0"
with open('fsconfig','a') as f:
 print('vendor/firmware/qcom/tb371fc 0 2000 755',file=f)
 for origin,dst in entries:
  assert (src/origin).is_file() and hashlib.sha256((src/origin).read_bytes()).hexdigest()==expected[dst]
  assert not Path(dst).exists() and Path(dst).parent==d
  shutil.copyfile(src/origin,dst)
  os.setxattr(dst,"security.selinux",l)
  print(dst+' 0 0 644',file=f)
print('single-source firmware',len(entries))
