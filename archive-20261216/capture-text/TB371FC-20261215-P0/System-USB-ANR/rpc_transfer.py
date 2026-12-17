import subprocess as sp,re
ad='D:/TB371FC/platform-tools/adb.exe'
d=sp.check_output([ad,'-s','TB371FC-UNIT-A','shell','ip -o -4 addr show wlan0; su 0 dumpsys adb | grep tls_port'],text=True)
ip=re.search(r'\binet ([0-9.]+)/',d)[1]+':'+re.search(r'tls_port=(\d+)',d)[1]
assert not ip.endswith(':0')
assert re.fullmatch(r'(?:192\.168\.|10\.)[\d.]+:\d+',ip)
import shlex,sys,hashlib
from pathlib import Path
usb=[ad,'-s','TB371FC-UNIT-A']
tls=[ad,'-s',ip]
control=tls
conn=sp.run([ad,'connect',ip],capture_output=True,text=True,timeout=10)
print(conn.returncode,conn.stdout.replace(ip,'tablet').strip())
import time,hashlib,shlex,tempfile,sys
from pathlib import Path
usb=[ad,'-s','TB371FC-UNIT-A']
tls=[ad,'-s',ip]
def read(link,cmd):
 r=sp.run(link+['shell','-T','su 0 sh -c '+shlex.quote('set -eu; '+cmd)],capture_output=True,text=True,timeout=15)
 if r.returncode:raise RuntimeError(str(r.returncode)+': '+r.stderr.replace(ip,'tablet'))
 return r.stdout.strip()
for link in (usb,tls):
 assert read(link,'getprop ro.serialno; pidof system_server; pidof adbd').split()==['TB371FC-UNIT-A','772','655']
assert 'platform-tools' in sp.check_output([ad,'server-status'],text=True)
def state():
 print(read(tls,'cat /proc/uptime; cat /sys/class/udc/*/state; dumpsys window displays | grep mCurrentFocus | head -1; logcat -d -b events -s am_anr | wc -l'),flush=True)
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
  r=sp.run(usb+['push','-Z',str(src),dest],capture_output=True,text=True,timeout=105)
  print('push',r.returncode,r.stdout[-140:],r.stderr[-200:],flush=True)
  r.check_returncode()
  up=n/(time.monotonic()-t)/1e6
  assert read(tls,'sha256sum '+dest).split()[0]==data
  t=time.monotonic()
  proc=sp.Popen(usb+['exec-out','cat '+dest],stdout=sp.PIPE)
  digest=hashlib.sha256()
  count=0
  while chunk:=proc.stdout.read(1024*1024):
   digest.update(chunk)
   count+=len(chunk)
  assert proc.wait(timeout=6)==0
  rate=n/(time.monotonic()-t)/1e6
  assert count==n and digest.hexdigest()==data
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
  assert int(read(usb,"grep MemAvailable /proc/meminfo").split()[1])>4194304
  assert int(read(usb,"df -k /dev |tail -1").split()[3])>2097152
  import os
  with tempfile.TemporaryDirectory(dir='.') as d:
   f=Path(d,'data.bin')
   with f.open('xb') as destfile:
    for i in range(128):destfile.write(os.urandom(8*1024*1024))
   test(f)
 else:raise ValueError()
finally:
 read(tls,'rmdir '+tmp)
