import argparse,hashlib,json,msvcrt,pathlib,re,subprocess,threading,time
import serial
from serial.tools import list_ports
root=pathlib.Path(r'D:\capture\test-281-native-fast-persistent')
d=root/'dot-adsp-r2-early-pas'
work=d/'live-kernelfw-1'
cand=work/'boot-r2-audio64-q6builtin-DIGITAL-NOT-FLASHED.img'
prior=d/'boot-r2-adsp-kernelfw-OFFLINE.img'
prior_hash='66c2fb32acf444a898bf34325ca161ea30bf572ca1583e4989de7a5cc502ec43'
rec='2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7'
expected='TB371FC-UNIT-A'
binroot=pathlib.Path(r'D:\TB371FC\platform-tools')
def sha(p): 
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def log(event,detail=None):
 v=[time.time(),event,detail]
 with (work/'native-q6-coldboot-live.jsonl').open('a',encoding='utf8') as f:f.write(json.dumps(v)+'\n')
 print(event, detail, flush=True)
def run(exe, *a, t=12):
 p=subprocess.run([str(binroot/exe),*a],capture_output=True,encoding='utf8',errors='replace',text=True,timeout=t,creationflags=subprocess.CREATE_NO_WINDOW)
 return p.returncode,p.stdout.strip(),p.stderr.strip()
def adb(c,t=12):return run('adb.exe','-d','shell',c,t=t)
def state():
 v=adb("getprop ro.serialno; getprop ro.boot.slot_suffix; getprop sys.boot_completed; cat /proc/sys/kernel/random/boot_id; getprop sys.usb.state")[1].splitlines()
 return v
def fb(*a,t=20):return run('fastboot.exe','-s',expected,*a,t=t)
def fastwait(seconds):
 end=time.monotonic()+seconds
 while time.monotonic()<end:
  q=run('fastboot.exe','devices',t=5)
  if re.fullmatch(expected+r'\s+fastboot',q[1]):
   props={}
   for k in ['serialno','product','current-slot','unlocked','partition-size:boot_a','is-userspace']:
    v=fb('getvar',k);log('FASTBOOT_'+k,v)
    m=re.search(re.escape(k)+r':\s*(\S+)',v[1]+'\n'+v[2]);props[k]=m[1] if m else None
   assert props['serialno']==expected and props['product']=='spinel' and props['current-slot']=='a',props
   assert props['unlocked']=='yes' and int(props['partition-size:boot_a'],0)==100663296,props
   assert props['is-userspace'] in ('no',None),props
   return
  time.sleep(.7)
 raise RuntimeError('No exclusively identified bootloader')
def flash(p):
 v=fb('flash','boot_a',str(p),t=75);log('FLASH_BOOT_A',v)
 assert v[0]==0 and re.search(r"Writing 'boot_a'\s+OKAY",v[1]+'\n'+v[2]),v
def watch(end):
 p=None
 with (work/'native-q6-coldboot-cdc.bin').open('xb',buffering=0) as f:
  while not end.is_set():
   try:
    if p is None:
     c=[x for x in list_ports.comports() if x.vid==0x1d6b and x.pid==0x106 and x.serial_number=='TB371FC-LINUX618-DIAG']
     if len(c)!=1:time.sleep(.2);continue
     p=serial.Serial(port=None, baudrate=115200,timeout=.15);p.dtr=False;p.rts=False;p.port=c[0].device;p.open()
    data=p.read(16384)
    if data:f.write(data)
   except (OSError,serial.SerialException):
    if p:p.close()
    p=None;time.sleep(.2)
  if p:p.close()
def main():
 p=argparse.ArgumentParser();p.add_argument('digest');p.add_argument('--apply-boot-a',action='store_true');a=p.parse_args()
 assert len(a.digest)==64 and sha(cand)==a.digest and cand.stat().st_size==100663296
 assert sha(prior)==prior_hash and prior.stat().st_size==100663296
 with (root/'dot-adsp-nativefw-7/board-owner.lock').open('r+b') as f:
  msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
  baseline=state();log('BEFORE',baseline)
  assert len(baseline)==5 and baseline[:3]==[expected,'_a','1'] and baseline[4]=='adb'
  h=adb('sha256sum /dev/block/by-name/boot_a /dev/block/by-name/recovery_a',t=30)[1].splitlines()
  assert h[0].startswith(prior_hash+' ') and h[1].startswith(rec+' ')
  dt=adb('sha256sum /dev/block/by-name/dtbo_a; getprop ro.boot.dtbo_idx',t=20)[1].splitlines()
  assert dt[0].startswith('c1000d95b0177df0f52b93a941352b42a6aaf6c8c64c2b4653778ac26cedd372 ') and dt[1]=='2'
  if not a.apply_boot_a:
   log('DRY_RUN_ONLY');return
  event=threading.Event(); th=threading.Thread(target=watch,args=(event,),daemon=True);th.start()
  changed=False
  try:
   v=run('adb.exe','-d','reboot','bootloader',t=10);log('ENTER_FASTBOOT',v)
   fastwait(70)
   changed=True;flash(cand)
   v=fb('reboot');log('REBOOT_CANDIDATE',v);assert v[0]==0,v
   deadline=time.monotonic()+170
   good=False
   while time.monotonic()<deadline:
    try:
     v=state()
     if len(v)==5 and v[:3]==[expected,'_a','1'] and v[3]!=baseline[3] and v[-1]=='adb':
      s=adb("cat /sys/class/remoteproc/remoteproc0/state; cat /proc/asound/cards; cat /proc/asound/pcm; cat /proc/uptime; sha256sum /dev/block/by-name/boot_a",t=24)
      log('COLD_STATE',s)
      if s[0]==0 and 'running' in s[1] and 'TDM' in s[1] and a.digest in s[1]:
       time.sleep(8);b=state();log('RECHECK',b)
       good=b==v
       if good:break
    except (OSError, subprocess.TimeoutExpired):
     pass
    time.sleep(2)
   if good:
    log('VERIFIED_ENUMERATION_ONLY')
    return
   raise RuntimeError('no verified cold-boot Q6/ALSA enumeration')
  except Exception as exc:
   log('TRIAL_FAILED',repr(exc))
   if changed:
    try:v=state()
    except Exception:v=[]
    if v and v[0]==expected:
     log('ENTER_ROLLBACK_FASTBOOT',run('adb.exe','-d','reboot','bootloader',t=10))
    fastwait(110);flash(prior);log('REBOOT_ROLLBACK',fb('reboot'))
   else:
    v=run('fastboot.exe','devices',t=6)
    if re.fullmatch(expected+r'\s+fastboot',v[1]): log('EXIT_UNWRITTEN_FASTBOOT',fb('reboot'))
   raise
  finally:
   event.set();th.join(2)
if __name__=='__main__':main()
