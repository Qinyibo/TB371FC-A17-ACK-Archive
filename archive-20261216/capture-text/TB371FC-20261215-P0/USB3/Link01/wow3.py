import subprocess as sp,re,shlex
ad="D:/TB371FC/platform-tools/adb.exe"
usb=[ad,'-s','TB371FC-UNIT-A']
d=sp.check_output(usb+['shell','ip -o -4 addr show wlan0; su 0 dumpsys adb | grep tls_port'],text=True)
ip=re.search(r'\binet ([0-9.]+)/',d)[1]+':'+re.search(r'tls_port=(\d+)',d)[1]
assert not ip.endswith(':0')
assert re.fullmatch(r'(?:192\.168\.|10\.)[\d.]+:\d+',ip)
tls=[ad,'-s',ip]
conn=sp.run([ad,'connect',ip],capture_output=True,text=True,timeout=8)
print(conn.returncode,conn.stdout.replace(ip,'tablet').strip())
def online(link):
 r=sp.run(link+['shell','getprop ro.serialno;cat /proc/sys/kernel/random/boot_id;pidof system_server'],timeout=6,text=True,capture_output=True)
 assert r.returncode==0
 return r.stdout.strip()
assert online(tls)==online(usb)
print("TLS validated")
from pathlib import Path
import sys,hashlib,time
run=sys.argv[1]
assert re.fullmatch('[a-z0-9-]+',run)
r=Path(run)
r.mkdir()
def sh(s,link=usb,timeout=7):
 x=sp.run(link+['shell','-T','su 0 sh -c '+shlex.quote('set -eu;set -o pipefail;'+s)],text=True,capture_output=True,timeout=timeout)
 if x.returncode:raise RuntimeError(str(x.returncode)+' '+x.stderr.replace(ip,'tablet')[:110])
 return x.stdout.strip()
def record(f,v):
 (r/f).write_text(v+'\n')
def station(phase):
 link=sh('iw dev wlan0 link')
 ipdata=sh('ip -o -4 addr show wlan0')
 addr=re.findall(r'\binet ([\d.]+/\d+)',ipdata)
 stamp=sh("iw dev wlan0 station dump | grep -F 'associated at [boottime]'")
 record('assoc-'+phase,stamp)
 assert len(addr)==1 and stamp and link.startswith('Connected to ')
 return (link.splitlines()[0],addr[0],stamp)
def status():
 return sh("cat /proc/uptime; cat /sys/power/suspend_stats/{success,fail,failed_freeze};cat /sys/class/udc/a600000.usb/state;cat /sys/class/backlight/panel0-backlight/bl_power;cat /sys/class/net/wlan0/operstate;ip -o -4 addr show wlan0 |wc -l;pidof system_server;pidof adbd;pidof hexagonrpcd;cat /sys/class/remoteproc/remoteproc*/state;cat /sys/class/power_supply/mm8013/{capacity,temp};cat /sys/class/net/wlan0/device/power/wakeup;iw phy phy0 wowlan show")
key=online(usb)
assert key.startswith('TB371FC-UNIT-A') and key==online(tls)
a=status()
record('baseline',a)
print('before',a.replace('\n',' '))
fields=a.splitlines()
assert fields[4:8]==['configured','4','up','1'] and fields[-2:]==['disabled','WoWLAN is disabled.']
assert int(fields[-4])>20
assert sh('cat /sys/class/rtc/rtc0/device/power/wakeup')=='enabled'
assert sh('cat /config/usb_gadget/g1/idProduct')=='0x4ee7'
orig=station("pre")
assert orig[0].startswith('Connected to ') and orig[1]
src=Path('timer-only')
sha='da8ba402648157747a4934ea5a03874b2e3cb8e78dc202536d9c3697a0d1adc4'
assert hashlib.sha256(src.read_bytes()).hexdigest()==sha
inst='/sys/kernel/tracing/instances/tb371fc_wow'
tmp=sh('mktemp -d /dev/diag.XXXXXXXX')
assert re.fullmatch('/dev/diag[.][a-zA-Z0-9]{8}',tmp)
path=tmp+'/timer-only'
record('scratch',tmp)
sh('chown shell:shell '+tmp)
sp.run(usb+['push',str(src),path],check=True,timeout=7)
try:
 assert sh('sha256sum '+path).split()[0]==sha
 sh('chmod 700 '+path+';mkdir '+inst)
 try:
  sh('cd '+inst+''';echo 0 > tracing_on
echo boot > trace_clock
echo 192 > buffer_size_kb
echo 1 > events/power/suspend_resume/enable
echo 1 > events/power/wakeup_source_activate/enable
echo 1 > events/power/wakeup_source_deactivate/enable
echo 1 > events/cfg80211/rdev_suspend/enable
echo 1 > events/cfg80211/rdev_resume/enable
echo 1 > tracing_on''')
  try:
   sh("iw phy phy0 wowlan enable disconnect")
   now=status()
   print('target',now.replace('\n',' '))
   record('target',now)
   assert 'wake up on disconnect' in now and 'enabled' in now
   assert 'alarm OK' in sh(path+' timer',tls)
   assert sh('cat /sys/class/backlight/panel0-backlight/bl_power')=='4'
   print('control alarm OK')
   gone=sp.Popen(usb+['wait-for-disconnect'])
   task=sp.Popen(tls+['shell','-T','su 0 sh -c '+shlex.quote(path+' cycle')],stdout=sp.PIPE,stderr=sp.PIPE,text=True)
   import concurrent.futures as futures
   with futures.ThreadPoolExecutor(max_workers=1) as pool:
    marker=pool.submit(task.stdout.readline).result(timeout=6)
    assert marker.strip()=="alarm armed",marker[:64]
   print('RTC armed; Android USB HAL reset')
   sh('svc usb resetUsbGadget',tls,timeout=22)
   assert gone.wait(timeout=20)==0
   sp.run(usb+['wait-for-device'],timeout=45,check=True)
   assert online(usb)==key
   record('first',status())
   try:out,err=task.communicate(timeout=22)
   except sp.TimeoutExpired:
    task.kill()
    out,err=task.communicate()
    print('TLS command timeout')
   print('TLS return',task.returncode,(out+err).replace(ip,'tablet')[:150])
   record('tls-result',str(task.returncode)+' '+(out+err).replace(ip,'tablet')[:150])
   b=status()
   record('after',b)
   print('after',b.replace('\n',' '))
   same=station("post")==orig
   print('association and IPv4 unchanged',same)
   record('same',str(same))
  finally:
   sh('iw phy phy0 wowlan disable')
   end=status()
   record('restored',end)
   print('restore',end.splitlines()[-2:])
   assert end.splitlines()[-2:]==fields[-2:]
 finally:
  sh('echo 0 > '+inst+'/tracing_on')
  t=sh('cat '+inst+'/trace')
  record('trace.txt',t)
  sh('echo 0 > '+inst+'/events/enable; rmdir '+inst)
finally:
 sh('rm '+path+'; rmdir '+tmp)
print('suspended','machine_suspend' in t)
print('trace',[s.split(': ')[-1] for s in t.splitlines() if 'rdev_suspend:' in s or 'machine_suspend[' in s])
assert int(b.splitlines()[1])==int(fields[1])+1 and b.splitlines()[2:13]==fields[2:13]
assert 'machine_suspend' in t and same
assert online(tls)==key
print('WIFI-VERIFIED',run)
assert task.returncode==0, 'the timer probe did not complete cleanly'
print('WOW-PASS',run)
