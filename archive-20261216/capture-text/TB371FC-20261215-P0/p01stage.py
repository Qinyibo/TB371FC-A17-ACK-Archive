from pathlib import Path
import sys,os,shutil,hashlib,subprocess as sp
a,b,p,u=map(Path,sys.argv[1:])
v=Path('vendor')
mod='android.hardware.power-service.tb371fc'
def binary(n):
 return Path(n)/'out/soong/.intermediates/device/lenovo/tb371fc/power'/mod/'android_vendor_arm64_armv8-a'/mod
assert binary('reference').read_bytes()==(Path('old/bin/hw')/mod).read_bytes()
assert binary('candidate').read_bytes()==binary('repro').read_bytes()
assert (Path('old/etc/init/hwc3-drm.rc').read_bytes()==(a/'external/drm_hwcomposer/hwc3/hwc3-drm.rc').read_bytes())
assert 'TARGET_USES_VULKAN := true' in (b/'BoardConfig.mk').read_text()
assert not v.exists()
sp.run(['cp','-a','old','vendor'],check=True)
for f,t in [(binary('candidate'),'bin/hw/'+mod),(b/'power/powerhint.json','etc/powerhint.json'),(b/'power/power.tb371fc.rc','etc/init/power.tb371fc.rc'),(b/'rootdir/init.tb371fc.rc','etc/init/hw/init.tb371fc.rc')]:
 (v/t).write_bytes(f.read_bytes())
tmp=Path('hwc3')
tmp.mkdir()
f=tmp/'hwc3-drm.rc'
shutil.copyfile(v/'etc/init'/f.name,f)
with (u.parents[1]/'patches/drm_hwcomposer-0002-tb371fc-display-cpuset.patch').open() as patch:
 sp.run(['patch','--batch','--forward','--fuzz=0','-p1'],stdin=patch,check=True)
(v/'etc/init'/f.name).write_bytes(f.read_bytes())
t=v/'etc/task_profiles.json'
t.write_bytes((b/'task_profiles.json').read_bytes())
os.chmod(t,0o644)
os.setxattr(t,'security.selinux',os.getxattr(v/'etc/init/hwc3-drm.rc','security.selinux'))
prop=v/'build.prop'
old=prop.read_text()
src=(b/'device.mk').read_text()
items=[x.strip().removesuffix(' \\') for x in src.splitlines() if x.strip().startswith('debug.sf.')]
assert len(items)==7 and old.count('vendor.minigbm.debug=nocompression\n')==1 and 'vendor.minigbm.debug' not in src
s=old.replace('vendor.minigbm.debug=nocompression\n','\n'.join(items)+'\n')
prop.write_text(s)
sp.run([a/'out/host/linux-x86/bin/post_process_props','--sdk-version','37','--kernel-version-file-for-uffd-gc',p/'clock/out/include/config/kernel.release',prop],check=True)
assert prop.read_text()==s
