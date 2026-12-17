import ctypes as t,os,stat,hashlib,re,shutil,sys
from pathlib import Path
a=Path(os.environ['A'])/'system/core/healthd'
b=Path(os.environ['B'])
assert re.search(r'^\s*charger_res_images_vendor\s*\\', (b/'device.mk').read_text(),re.M)
bp=(a/'Android.bp').read_text()
names=re.findall(r'"([^"]+_default_vendor)"',next(x for x in re.findall(r'phony\s*\{(.*?)\n\}',bp,re.S) if 'name: "charger_res_images_vendor"' in x))
assert len(set(names))==len(names)==3
path=Path('vendor/etc/res/images/default/charger')
files={}
for n in names:
 d=next(x for x in re.findall(r'prebuilt_etc\s*\{(.*?)\n\}',bp,re.S) if '"'+n+'"' in x)
 assert 'vendor: true' in d
 v=dict(re.findall(r'(src|relative_install_path|filename): "([^"]+)"',d))
 out=Path("vendor/etc")/v['relative_install_path']/v['filename']
 assert out.parent==path
 files[out]=a/v['src']
assert len(files)==3
folders=[path.parents[2],path.parents[1],path.parent,path]
if sys.argv[1]=='install':
 assert not folders[0].exists()
 with Path('fsconfig').open('a') as fs:
  for d in folders:
   d.mkdir()
   print(d,'0 2000 755',file=fs)
  for dst,src in files.items():
   shutil.copyfile(src,dst)
   print(dst,'0 0 644',file=fs)
  for dst in (*folders,*files):
   os.setxattr(dst,'security.selinux',b'u:object_r:vendor_configs_file:s0\0')
elif sys.argv[1]=='check':
 exec(Path('inventory.py').read_text())
 l,r=inventory(Path('baseline')),inventory(Path('output'))
 expect={str(x.relative_to('vendor')) for x in [*folders,*files]}
 assert len(l)==695 and len(r)==702
 assert set(r)-set(l)==expect and all(l[k]==r[k] for k in l)
 for dst in (*folders,*files):
  key=str(dst.relative_to('vendor'))
  mode,uid,gid,attrs,actual=r[key]
  assert attrs['security.selinux'].rstrip(b'\0')==b'u:object_r:vendor_configs_file:s0'
  assert uid==0 and (stat.S_IMODE(mode),gid)==((0o644,0) if dst in files else (0o755,2000))
  if dst in files:assert actual==digest(files[dst])
  print('validated',key,actual)
else:raise ValueError(sys.argv[1])
