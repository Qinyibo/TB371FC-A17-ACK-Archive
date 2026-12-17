set -euo pipefail
cd "$VF6"
tool=reload/aosp17/kernel/unified
mkdir -p "$tool"
cp "$U/check-vendor.py" "$U/vendor.list" "$tool/"
cp "$P/stock-elf-01/replay/aosp17/kernel/unified/boot.load" "$tool/"
cmp "$tool/boot.load" modules/boot/modules.load
ln -s "$U/../../device" reload/aosp17/device
mount -t erofs -o ro,loop,nodev,nosuid,noexec "$C/vendor-usb01.img" baseline
mount -t erofs -o ro,loop,nodev,nosuid,noexec "$VE6/vendor-fw06.img" output
python3 -B "$tool/check-vendor.py" output "$VF6"
python3 -B - <<'PY'
import runpy,shutil,os
from pathlib import Path
g=runpy.run_path('reload/aosp17/kernel/unified/check-vendor.py')['check_reload_firmware']
p=Path('negative')
for sub in ('qcom/tb371fc','ath11k/QCA6390/hw2.0'):
 path=Path('firmware')/sub
 shutil.copytree(Path('output')/path,p/path)
def reject(name,root,expected):
 try: g(root)
 except ValueError as exc:
  assert expected in str(exc),exc
  print('PASS rejected',name,expected)
 else:raise RuntimeError(name)
reject('old UG01',Path('baseline'),'venus.')
g(p)
for f in ('qcom/tb371fc/venus.b09','qcom/tb371fc/venus.mdt','ath11k/QCA6390/hw2.0/board-2.bin'):
 path=p/'firmware'/f
 orig=path.with_suffix('.test')
 path.rename(orig)
 reject('missing',p,f)
 path.symlink_to(orig.name)
 reject('symlink',p,f)
 path.unlink()
 orig.rename(path)
 ctx=os.getxattr(path,'security.selinux')
 os.setxattr(path,'security.selinux',b'u:object_r:vendor_file:s0\0')
 reject('bad label',p,'label mismatch')
 os.setxattr(path,'security.selinux',ctx)
 g(p)
print('PASS restored')
PY
umount output
umount baseline
