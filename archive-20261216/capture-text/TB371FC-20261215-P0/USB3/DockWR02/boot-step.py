import subprocess as sp,hashlib,os,sys,time,re
from pathlib import Path
root=Path('../..').resolve()
serial='TB371FC-UNIT-A'
adb=['D:/TB371FC/platform-tools/adb.exe','-s',serial]
fb=['D:/TB371FC/platform-tools/fastboot.exe','-s',serial]
def run(args,t=12,verbose=True):
 p=sp.run(args,stdout=sp.PIPE,stderr=sp.STDOUT,timeout=t,text=True)
 if verbose or p.returncode:print(p.stdout.strip()[-980:],flush=True)
 if p.returncode or 'FAILED (' in p.stdout:raise RuntimeError(args[2:])
 return p.stdout.strip()
def shell(cmd,t=10,verbose=True):
 return run(adb+['shell','-T',cmd],t,verbose)
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
images={'wr01':(root/'WiFi-Recovery01/boot-wr01.img',31649792,'35ca16aed81b68a85f05187cad5a6e361c0f6e399719e8f0ff26e97129158c44'),
'role':(Path('boot-role.img'),31649792,'6513030041cc613db842b42b0f7685942fe7d475da7f01ec75501e5355e2eeac'),
'dp':(Path('boot-dp.img'),31657984,'ab22a4b20df7cc7a462092ad1e68d57143e01b9769ddebd7467ba0dd8988ef5a')}
if len(sys.argv)!=2 or sys.argv[1] not in images: raise ValueError('one stage required')
for f,n,h in images.values():
 if f.stat().st_size!=n or sha(f)!=h: raise ValueError(f)
def fget(k):
 s=run(fb+['getvar',k],t=17)
 m=re.findall('(?m)^'+re.escape(k)+r':\s*([^\s]+)\s*$',s)
 if len(m)!=1: raise ValueError(k)
 return m[0]
for k,val in [('serialno',serial),('product','spinel'),('current-slot','a'),('is-userspace','no'),('unlocked','yes'),('slot-successful:a','yes')]:
 if fget(k)!=val: raise ValueError(k)
if int(fget('slot-retry-count:a'),0)<4:raise ValueError('retry')
if int(fget('partition-size:boot_a'),0)!=100663296:raise ValueError('size')
s=run(fb+['flash','boot_a',str(images[sys.argv[1]][0])],t=35)
if "Writing 'boot_a'" not in s or s.count('OKAY')<2:raise RuntimeError('flash')
run(fb+['reboot'])
