import hashlib
from pathlib import Path
from zipfile import ZipFile, ZIP_STORED
src=Path(__file__).resolve().parent
images=('system.img','vendor.img','boot-first-install-a.img','boot-normal-a.img','dtbo-a.img','metadata-empty.ext4','vbmeta-test-a.img')
files=images+('README.md','AI-HANDOFF.md','Install-TB371FC.py','INSTALL.cmd','FINISH-TO-NORMAL.cmd','rebuild-clean-system.sh','build-first-install-boot.sh','SHA256SUMS','USB-R2-AND-TIMI-TRIAGE.md','capture-usb-awake-sleep.sh','build-usb-r2-system.sh')
zipname=src.parent/'TB371FC-281-FULL-TEST-ROM-USB-R2.zip'
def sha(f):
    with f.open('rb') as x: return hashlib.file_digest(x,'sha256').hexdigest()
assert (src/'system-descriptor.img').stat().st_size==512
assert (src/'system.img').stat().st_size>1721978880
assert (src/'vendor.img').stat().st_size==541409280
assert sha(src/'vendor.img')=='f0aa7f96c915b6d01731d05f4722cba157a06dbbb1970550b9fb24b7b1886c76'
expected={}
for n in images:
    expected[n]=sha(src/n)
    print(n, (src/n).stat().st_size,expected[n],flush=True)
(src/'SHA256SUMS').write_text(''.join(f'{expected[n]}  {n}\n' for n in images),encoding='ascii',newline='\n')
tmp=zipname.with_suffix('.partial')
with ZipFile(tmp,'x',ZIP_STORED,allowZip64=True) as z:
    for n in files:
        print('Packing',n,flush=True)
        z.write(src/n,n)
with ZipFile(tmp) as z:
    assert len(z.namelist())==len(files) and set(z.namelist())==set(files)
    for n in images:
        with z.open(n) as inp:
            h=hashlib.file_digest(inp,'sha256').hexdigest()
        assert h==expected[n],f'zip readback mismatch: {n}'
    for n in set(files)-set(images):
        assert z.read(n)==(src/n).read_bytes(),n
assert not zipname.exists()
tmp.rename(zipname)
h=sha(zipname)
zipname.with_suffix('.zip.sha256').write_text(f'{h}  {zipname.name}\n',encoding='ascii')
print('COMPLETE',zipname,zipname.stat().st_size,h,flush=True)
