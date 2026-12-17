from pathlib import Path
import re,os,subprocess as sp,hashlib
board,tree,old=[Path(os.environ[k]) for k in ("B","A","UG")]
bp=tree/'system/core/healthd/Android.bp'
text=bp.read_text()
module='charger_res_images_vendor'
mk=(board/'device.mk').read_text()
def check(m):
 groups=re.findall(r'^PRODUCT_PACKAGES\s*\+=\s*(.*)$',m.replace(chr(92)+'\n',' '),re.M)
 assert sum(g.split().count(module) for g in groups)==1
check(mk)
try:check(mk.replace(module,''))
except AssertionError:print('PASS missing package rejected')
else:raise AssertionError('missing package accepted')
lines=next(s for s in re.findall(r'phony\s*\{(.*?)\n\}',text,re.S) if f'name: "{module}"' in s)
want=re.findall('"([^"]+_default_vendor)"',lines)
assert len(want)==3
binary=(old/'vendor/bin/hw/android.hardware.health-service.tb371fc').read_bytes()
assert b'/vendor/etc/res/images/default/' in binary
assert '--charger' in (board/'health/android.hardware.health-service.tb371fc.rc').read_text()
for name in want:
 entry=next(e for e in re.findall(r'prebuilt_etc\s*\{(.*?)\n\}',text,re.S) if f'name: "{name}"' in e)
 assert 'vendor: true' in entry
 vals=dict(re.findall(r'(src|relative_install_path|filename): "([^"]+)"',entry))
 dest=Path('vendor/etc')/vals['relative_install_path']/vals['filename']
 assert str(dest.parent)=='vendor/etc/res/images/default/charger'
 assert ('charger/'+vals['filename']).encode() in binary
 data=(bp.parent/vals['src']).read_bytes()
 assert data[:8]==bytes.fromhex('89504e470d0a1a0a')
 assert not (old/dest).exists()
 print('PASS',dest,len(data),hashlib.sha256(data).hexdigest())
