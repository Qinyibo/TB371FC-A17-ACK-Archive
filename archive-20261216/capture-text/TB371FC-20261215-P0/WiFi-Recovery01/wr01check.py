import subprocess as sp, re, hashlib, time, sys
from pathlib import Path
fb=['D:/TB371FC/platform-tools/fastboot.exe','-s','TB371FC-UNIT-A']
current=Path('../boot-ss03.img')
image=Path('boot-wr01.img')
def verify(p,n,s):
 if p.stat().st_size!=n or hashlib.sha256(p.read_bytes()).hexdigest()!=s:
  raise ValueError(str(p))
verify(current,31649792,'36c35f0136ed6016b37cf6d306774806bf02ab232c8918e5984f7464953663bd')
verify(image,31649792,'35ca16aed81b68a85f05187cad5a6e361c0f6e399719e8f0ff26e97129158c44')
verify(Path('../vendor-usb01.img'),109772800,'635bb7b8f929d836ec41522f2df6f3ee5e0f852d9ac0f4890ef6285daf653af7')
def run(*args,limit=7):
 p=sp.run(fb+list(args),stdout=sp.PIPE,stderr=sp.STDOUT,text=True,timeout=limit)
 print(p.stdout.rstrip(),flush=True)
 if p.returncode or 'FAILED' in p.stdout: raise RuntimeError(args)
 return p.stdout
def value(k,limit=7):
 s=run('getvar',k,limit=limit)
 m=re.findall('(?m)^'+re.escape(k)+r':\s*([^\s]+)\s*$',s)
 if len(m)!=1:raise RuntimeError(k)
 return m[0]
def check():
 for k,v in [('serialno','TB371FC-UNIT-A'),('product','spinel'),('is-userspace','no'),('unlocked','yes'),('current-slot','a'),('slot-successful:a','yes')]:
  if value(k,40 if k=='serialno' else 7)!=v:raise ValueError(k)
 if int(value('slot-retry-count:a'),0)<4:raise ValueError('insufficient retry margin')
 if int(value('partition-size:boot_a'),0)!=100663296:raise ValueError('boot size')
if __name__=='__main__':
 check()
 print('WR01_CHECKED')
