from pathlib import Path
import shutil,hashlib,sys,os
a,m,p,b,o=map(Path,sys.argv[1:])
mod='android.hardware.power-service.tb371fc'
prev=m/'power30/out-final34'
sub='device/lenovo/tb371fc/power'
obj='out/soong/.intermediates/'+sub+'/'+mod+'/android_vendor_arm64_armv8-a'
base=m/'power30/target/power'
cmd=(prev/'do-build').read_text().splitlines()
assert len(cmd)==6 and cmd[1].endswith('Power.cpp')
assert all((b/'power'/f).read_bytes()==(base/f).read_bytes() for f in ['PerfHints.h','Sessions.h','Sessions.cpp','PerfHints.cpp'])
rsp=(prev/'unstripped'/(mod+'.rsp')).read_text()
lib=next(s for s in rsp.split() if s.endswith('/libperfmgr.so'))
dep=p/'hwui01/vendor/lib64/libperfmgr.so'
assert hashlib.sha256(dep.read_bytes()).hexdigest()=='2b788bcfec885c429c2e9be8e1593bfa5834cf0d4a59fe49f820735fd7451b0c'
rules=[]
for variant,src in [('reference',base),('candidate',b/'power'),('repro',b/'power')]:
 tree=o/variant
 dest=tree/obj
 unit=dest/'obj'/sub
 unit.mkdir(parents=True,exist_ok=True)
 (dest/'unstripped').mkdir(exist_ok=True)
 for name in ['PerfHints','Sessions']:
  shutil.copy2(prev/'obj'/sub/(name+'.o'),unit/(name+'.o'))
 for name in ['prebuilts','system','hardware','external','bionic','libnativehelper','frameworks','build','tools','art','vendor']:
  if (a/name).exists() and not (tree/name).exists():(tree/name).symlink_to(a/name)
 (tree/sub).parent.mkdir(parents=True,exist_ok=True)
 if not (tree/sub).exists():(tree/sub).symlink_to(src)
 for name in ['host','soong/.intermediates/hardware','soong/.intermediates/system','soong/.intermediates/bionic','soong/.intermediates/external','soong/.intermediates/frameworks','soong/.intermediates/libnativehelper','soong/aidl','target','soong/ndk','soong/sysroot']:
  if (a/'out'/name).exists() and not (tree/'out'/name).exists():(tree/'out'/name).symlink_to(a/'out'/name)
 (dest/'unstripped'/(mod+'.rsp')).write_text(rsp.replace(lib,str(dep)))
 for k,ix in enumerate([1,4,5]):
  name=variant+str(k)
  out=[unit/'Power.o',dest/'unstripped'/mod,dest/mod][k]
  ins=[src/'Power.cpp',unit/'Power.o',dest/'unstripped'/mod][k]
  rules.extend(['rule '+name,'  command = cd '+str(tree)+' && '+cmd[ix].replace('$','$$'),'build '+str(out)+': '+name+' '+str(ins)])
(o/'build.ninja').write_text('\n'.join(rules)+'\n')
