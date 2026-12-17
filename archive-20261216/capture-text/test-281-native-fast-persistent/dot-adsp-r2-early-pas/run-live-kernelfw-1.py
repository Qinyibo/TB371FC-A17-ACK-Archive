import hashlib,json,threading,subprocess,re,time,msvcrt,sys
from pathlib import Path
import serial
from serial.tools import list_ports
root=Path(r'D:\capture\test-281-native-fast-persistent')
out=root/'dot-adsp-r2-early-pas'/'live-kernelfw-1'
out.mkdir(exist_ok=False)
A=r'D:\TB371FC\platform-tools\adb.exe'; F=r'D:\TB371FC\platform-tools\fastboot.exe'
ID='TB371FC-UNIT-A'
B='36ff107a7c043879fe9700fb951906bf3ca651b6df906bcd85defb5f1664225f'
R='2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7'
D='c1000d95b0177df0f52b93a941352b42a6aaf6c8c64c2b4653778ac26cedd372'
C='66c2fb32acf444a898bf34325ca161ea30bf572ca1583e4989de7a5cc502ec43'
orig=Path(r'D:\capture\TB371FC-281-FULL-USB-R2\boot-normal-a.img')
img=out.parent/'boot-r2-adsp-kernelfw-OFFLINE.img'
def req(b,m):
 if not b: raise RuntimeError(m)
def run(exe,*args,t=8):
 try:
  q=subprocess.run([exe,*args],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=t)
  return q.returncode,(q.stdout+q.stderr).decode('utf8','replace').replace('\r','').strip()
 except subprocess.TimeoutExpired:return 124,'timeout'
def adb(*args,t=8):return run(A,'-d',*args,t=t)
def sh(s,t=8):
 c,x=adb('shell',s,t=t);req(c==0,x);return x
def fb(*args,t=12):
 c,x=run(F,'-s',ID,*args,t=t);req(c==0,x);return x
def var(k):
 q=fb('getvar',k)
 m=re.search(r'(?m)^\s*'+re.escape(k)+r':\s*(\S+)',q)
 req(m is not None,'unreadable Fastboot var '+k);return m[1]
def log(e,**kw):
 with (out/'events.jsonl').open('a',encoding='utf8') as f:f.write(json.dumps(dict(t=time.time(),event=e,**kw))+'\n')
 print(e,kw,flush=True)
def mode():
 c,o=adb('shell','getprop ro.boot.serialno; getprop ro.boot.slot_suffix; id -u; getprop sys.boot_completed; getprop ro.twrp.version',t=3)
 o=o.splitlines()
 if c==0 and len(o)>=3 and o[:3]==[ID,'_a','0']:
  if len(o)>=5 and re.match(r'^\d+\.',o[4]):return 'twrp'
  if len(o)>=4 and o[3]=='1':return 'android'
  return 'adb-early'
 if run(F,'devices',t=2)[1].split()==[ID,'fastboot']:return 'fastboot'
 return 'offline'
def part(n):return sh('sha256sum /dev/block/by-name/'+n,t=35).split()[0]
def hf(p):
 req(p.stat().st_size==100663296,'size gate')
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write_twrp(src,sha):
 req(mode()=='twrp','not in verified TWRP')
 c,z=adb('push',str(src),'/tmp/tb371fc-adsp-boot-a.img',t=95);req(c==0,z)
 req(sh('sha256sum /tmp/tb371fc-adsp-boot-a.img',26).split()[0]==sha,'staged bytes mismatch')
 status,detail=adb('shell','dd if=/tmp/tb371fc-adsp-boot-a.img of=/dev/block/by-name/boot_a bs=1048576 count=96 conv=fsync && sync',t=85)
 log('BOOT_ONLY_WRITE',image=sha,status=status,detail=detail)
 req(status==0 and part('boot_a')==sha,'boot write hash verification failed')
def enter_recovery():
 req(adb('reboot','recovery')[0]==0,'no recovery reboot')
 end=time.monotonic()+80;tried=False
 while time.monotonic()<end:
  m=mode()
  if m=='twrp':return True
  if m=='fastboot' and not tried:
   tried=True;fb('reboot','recovery')
  time.sleep(2)
 return False
def rollback(m):
 log('ROLLBACK_REQUESTED',mode=m)
 if m in ('android','adb-early'):
  req(enter_recovery(),'no recovery transport for rollback');m='twrp'
 if m=='twrp':
  req(part('recovery_a')==R and part('dtbo_a')==D,'rollback companion hash drift')
  write_twrp(orig,B)
  req(adb('reboot',t=10)[0]==0,'normal reboot from TWRP failed')
 elif m=='fastboot':
  req([var(k) for k in ('serialno','product','current-slot','is-userspace','unlocked')]==[ID,'spinel','a','no','yes'],'fastboot rollback identity')
  req(int(var('partition-size:boot_a'),0)==orig.stat().st_size,'fastboot rollback size')
  fb('flash','boot_a',str(orig),t=95);fb('reboot')
 else:raise RuntimeError('no remote transport; no other writes')
 end=time.monotonic()+120
 while time.monotonic()<end:
  if mode()=='android':
   req(part('boot_a')==B,'R2 restore readback mismatch');log('R2_ROLLBACK_VERIFIED');return
  time.sleep(2)
 log('R2_ROLLBACK_BOOT_NOT_CONFIRMED')
done=threading.Event()
def cdc():
 p=None
 with (out/'cdc.bin').open('wb',buffering=0) as raw:
  while not done.is_set():
   try:
    if p is None:
     ports=[x for x in list_ports.comports() if x.vid==0x1d6b and x.pid in (0x0104,0x0106)]
     if len(ports)==1:p=serial.Serial(ports[0].device,115200,timeout=.12)
     else:done.wait(.35);continue
    b=p.read(min(16384,p.in_waiting or 1))
    if b:raw.write(b)
   except (OSError,serial.SerialException):
    if p is not None:
     try:p.close()
     except OSError:pass
    p=None;done.wait(.35)
 if p is not None:p.close()
sample=r"""cat /proc/uptime; echo DT; tr -d '\000' </proc/device-tree/soc@0/remoteproc@17300000/status; echo; for f in /sys/class/remoteproc/remoteproc*/name; do [ ! -r "$f" ] || printf 'RPROC:%s:%s\n' "$(cat "$f")" "$(cat "$(dirname "$f")/state")"; done; ls /sys/bus/rpmsg/devices 2>/dev/null; [ ! -r /proc/asound/cards ] || cat /proc/asound/cards; dmesg | grep -Ei 'adsp[.]mdt|17300000[.]remoteproc|remoteproc.*adsp|TB371FC_ADSP_EARLY|bringing up adsp|adsp.*(pas|glink|error|fail|running)' | tail -50"""
changed=False
with (root/'dot-adsp-nativefw-7/board-owner.lock').open('a+b') as lock:
 lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
 req(hf(orig)==B and hf(img)==C,'candidate or rollback hash')
 req(mode()=='twrp' and part('boot_a')==B and part('recovery_a')==R and part('dtbo_a')==D,'independent TWRP and original hashes')
 pw=sh('for f in capacity voltage_now; do cat /sys/class/power_supply/battery/$f; done').splitlines()
 if len(pw)==2:
  cap=int(pw[0]); mv=int(pw[1]); mv=mv//1000 if mv>100000 else mv
 else:raise RuntimeError('refuse without power evidence')
 req(cap>=40 and mv>=3650,'TWRP power preflight: '+str((cap,mv)))
 log('PASS_RECOVERY_AND_POWER',pct=cap,mv=mv)
 watch=threading.Thread(target=cdc,daemon=True);watch.start()
 try:
  changed=True
  write_twrp(img,C)
  c,v=adb('reboot',t=10);req(c==0,v)
  log('ADSP_CANDIDATE_REBOOTED')
  start=time.monotonic(); end=start+160; last=None; ok=None
  while time.monotonic()<end:
   m=mode(); adsp=False
   if m!=last:log('TRANSPORT',mode=m);last=m
   if m=='fastboot' or (m=='twrp' and time.monotonic()-start>15):
    changed=False;rollback(m);sys.exit(3)
   if m in ('adb-early','android'):
    c,z=adb('shell',sample,t=8)
    if c==0:
     with (out/'audio-samples.txt').open('a',encoding='utf8') as f:f.write('\n==== '+str(time.time())+' '+m+'\n'+z+'\n')
     adsp=bool(re.search(r'(?m)^RPROC:(?:adsp|[^:\r\n]*17300000[^:\r\n]*):running$',z))
     if m=='android' and adsp:
      if ok is None:ok=time.monotonic();log('ADSP_RUNNING_ON_ANDROID')
      if time.monotonic()-ok>=23:
       req(part('boot_a')==C and part('recovery_a')==R,'postboot control mismatch')
       log('ADSP_RUNNING_STABLE_NO_AMPS');sys.exit(0)
     else:ok=None
     try:uptime=float(z.split()[0])
     except (ValueError,IndexError):uptime=0
     if m=='android' and uptime>=90 and not adsp:
      log('ADSP_DID_NOT_RUN',uptime=uptime);changed=False;rollback(m);sys.exit(5)
   elif m=='offline':ok=None
   time.sleep(3)
  m=mode()
  if m!='offline':log('ADSP_UNVERIFIED_TIMEOUT');changed=False;rollback(m)
  else:log('ADSP_NO_REMOTE_TRANSPORT_AFTER_WAIT',cdc_bytes=(out/'cdc.bin').stat().st_size)
  sys.exit(6)
 except Exception as exc:
  log('CONTROL_ERROR',reason=str(exc))
  if changed:
   m=mode()
   if m!='offline':
    try:rollback(m)
    except Exception as e:log('ROLLBACK_ERROR',reason=str(e))
  raise
 finally:
  done.set();watch.join(timeout=1.5)
