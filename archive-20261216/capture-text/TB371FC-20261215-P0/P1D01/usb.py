from pathlib import Path
import subprocess as sp, shlex, hashlib, re, sys
adb=['D:/TB371FC/platform-tools/adb.exe','-s','TB371FC-UNIT-A']
def shell(cmd):
 return sp.check_output(adb+['shell','-T','su 0 sh -c '+shlex.quote('set -eu; '+cmd)],text=True,timeout=25).strip()
tmp=shell("mktemp -d /dev/display.XXXXXXXX")
assert re.fullmatch('/dev/display[.][a-zA-Z0-9]{8}',tmp)
print(tmp,flush=True)
shell('chown shell:shell '+tmp)
def push(name):
 sp.run(adb+['push',name,tmp+'/'],check=True)
 assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==shell('sha256sum '+tmp+'/'+name).split()[0]
import time
file=Path('../vendor-soc01.img')
size=file.stat().st_size
sha=hashlib.sha256(file.read_bytes()).hexdigest()
assert sha=='3796920f2949260da7b3cfe7763cd1fbc5fc0ede5766369f62dd27dda9fe1d84'
dest=tmp+'/data.bin'
try:
 print(shell("cat /sys/class/udc/*/{current_speed,maximum_speed}; getprop sys.usb.state"))
 start=time.perf_counter()
 sp.run(adb+['push','-Z',str(file),dest],check=True,timeout=30)
 print('push MB/s',size/1e6/(time.perf_counter()-start),flush=True)
 assert shell('sha256sum '+dest).split()[0]==sha
 start=time.perf_counter()
 with sp.Popen(adb+['exec-out','cat '+dest],stdout=sp.PIPE) as p:
  got=hashlib.file_digest(p.stdout,'sha256').hexdigest()
  assert p.wait(timeout=10)==0
 print('read MB/s',size/1e6/(time.perf_counter()-start))
 assert got==sha
 print(size,got,'match')
finally:
 shell('rm '+dest+' && rmdir '+tmp)
