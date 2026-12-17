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
images={
 'ug03':(Path('vendor-ug03.img'),110526464,'d8b821a89d207043d572ce6943aaade25011010ef492033bfd29394e07878b0f'),
 'ug01':(root/'vendor-usb01.img',109772800,'635bb7b8f929d836ec41522f2df6f3ee5e0f852d9ac0f4890ef6285daf653af7'),
 'fw06':(root/'Venus-FW06/vendor-fw06.img',110522368,'c606d80f713a9e5839a9763efaaab1f079d7f8175720f20e8cdf330e49b4bb49'),
 'dr01':(Path('vendor-dr01.img'),110522368,'ff9e8b0f9f4016729600113a949c7590a8cab59173318d091c0e3d955f6c2aa7')}
if len(sys.argv)!=3 or (sys.argv[1],sys.argv[2]) not in [('ug03','dr01'),('dr01','ug03'),('ug01','fw06'),('fw06','ug01'),('fw06','dr01'),('dr01','fw06')]:raise ValueError('expected adjacent vendor stages')
src,dst=sys.argv[1:]
script=root/'vendor-a.sh'
if sha(script)!='885d077d7ce40cbe8ec52c0fa762237bcbe4b63e9b5cad17955e052ceb2348b3':raise ValueError('script')
for f,n,h in (images[src],images[dst]):
 if f.stat().st_size!=n or sha(f)!=h:raise ValueError(f)
if shell('getprop ro.serialno;getprop ro.boot.slot_suffix;getprop ro.boot.verifiedbootstate')!=serial+'\n_a\norange':raise ValueError('wrong device')
if not shell('getprop ro.twrp.version'):raise ValueError('recovery required')
run(adb+['push',str(script),'/tmp/vendor-a.sh'])
run(adb+['push',str(images[dst][0]),'/tmp/rc01.raw'],t=65)
out=shell('sh /tmp/vendor-a.sh %d %s %d %s'%(*images[src][1:],*images[dst][1:]),t=38)
if 'vendor_a readback bytes=%d sha256=%s'%images[dst][1:] not in out:raise ValueError('unverified')
print('VERIFIED',dst)
