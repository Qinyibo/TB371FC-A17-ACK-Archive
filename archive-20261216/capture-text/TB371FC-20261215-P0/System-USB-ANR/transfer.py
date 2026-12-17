import subprocess as sp,re
ad='D:/TB371FC/platform-tools/adb.exe'
m=sp.check_output([ad,'mdns','services'],text=True)
found=[l.split()[-1] for l in m.splitlines() if 'TB371FC-UNIT-A' in l and '_adb-tls-connect' in l]
assert len(found)==1
ip=found[0]
assert re.fullmatch(r'(?:192\.168\.|10\.)[\d.]+:\d+',ip)
import time,hashlib,shlex,tempfile,sys
from pathlib import Path
usb=[ad,'-s','TB371FC-UNIT-A']
tls=[ad,'-s',ip]
def read(link,cmd):
 r=sp.run(link+['shell','-T','su 0 sh -c '+shlex.quote('set -eu; '+cmd)],capture_output=True,text=True,timeout=6)
 if r.returncode:raise RuntimeError(str(r.returncode)+': '+r.stderr.replace(ip,'tablet'))
 return r.stdout.strip()
for link in (usb,tls):
 assert read(link,'getprop ro.serialno; pidof system_server; pidof adbd').split()==['TB371FC-UNIT-A','769','660']
assert 'platform-tools' in sp.check_output([ad,'server-status'],text=True)
def state():
 print(read(tls,'cat /proc/uptime; cat /sys/class/udc/*/state; dumpsys window displays | grep mCurrentFocus | head -1; logcat -d -b events -s am_anr | grep -c am_anr'),flush=True)
state()
tmp=read(tls,'mktemp -d /dev/tbtransfer.XXXXXXXX')
assert re.fullmatch('/dev/tbtransfer[.][a-zA-Z0-9]{8}',tmp)
print('scratch',tmp,flush=True)
read(tls,'chown shell:shell '+tmp)
dest=tmp+'/input.bin'
def test(src):
 data=hashlib.sha256(src.read_bytes()).hexdigest()
 n=src.stat().st_size
 print('start',n,flush=True)
 t=time.monotonic()
 try:
  r=sp.run(usb+['push','-Z',str(src),dest],capture_output=True,text=True,timeout=14)
  print('push',r.returncode,r.stdout[-140:],r.stderr[-200:],flush=True)
  r.check_returncode()
  up=n/(time.monotonic()-t)/1e6
  assert read(tls,'sha256sum '+dest).split()[0]==data
  t=time.monotonic()
  b=sp.check_output(usb+['exec-out','cat '+dest],timeout=14)
  rate=n/(time.monotonic()-t)/1e6
  assert len(b)==n and hashlib.sha256(b).hexdigest()==data
  print('PASS bytes',n,'push/read MB/s',round(up,2),round(rate,2),'both SHA256',data,flush=True)
 finally:
  print(read(tls,'cat /proc/uptime; ls -l '+tmp+'; cat /sys/class/udc/*/state; pidof adbd; pidof system_server'),flush=True)
  read(tls,'if test -f '+dest+'; then rm '+dest+'; fi')
 state()
try:
 if sys.argv[1]=='small':
  with tempfile.TemporaryDirectory(dir='.') as d:
   src=Path(d,'small.bin')
   src.write_bytes(bytes(range(256))*32768)
   test(src)
  test(Path('../boot-prime01.img'))
 elif sys.argv[1]=='large':
  assert read(usb,'cat /sys/class/udc/*/state')=='configured'
  test(Path('../vendor-soc01.img'))
 else:raise ValueError()
finally:
 read(tls,'rmdir '+tmp)
