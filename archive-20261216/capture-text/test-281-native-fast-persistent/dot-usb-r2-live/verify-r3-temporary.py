#!/usr/bin/env python3
"""TB371FC R3: permit only temporary Fastboot boot, with no partition writes."""
import contextlib, hashlib, json, msvcrt, pathlib, re, subprocess, sys, time
root=pathlib.Path(r'D:\capture\test-281-native-fast-persistent')
here=root/'dot-usb-r2-live'
A=r'D:\TB371FC\platform-tools\adb.exe'
F=r'D:\TB371FC\platform-tools\fastboot.exe'
ID='TB371FC-UNIT-A'
PORT='a600000.usb'
base_boot='36ff107a7c043879fe9700fb951906bf3ca651b6df906bcd85defb5f1664225f'
base_dtbo='c1000d95b0177df0f52b93a941352b42a6aaf6c8c64c2b4653778ac26cedd372'
base_recovery='2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7'
p=here/'boot-usb-r3-candidate-a.img'
def need(test,msg):
 if not test:raise RuntimeError(msg)
def log(event,**kw):
 rec=dict(t=time.time(),event=event,**kw)
 with (here/'usb-r3-live-temporary.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(rec)+'\n')
 print(event,kw,flush=True)
def invoke(args,sec=10,check=True,mer=False):
 q=subprocess.run(args,capture_output=True,encoding='utf-8',errors='replace',
   timeout=sec,creationflags=subprocess.CREATE_NO_WINDOW)
 out=q.stdout.strip()
 if mer:out+='\n'+q.stderr.strip()
 if check and q.returncode:raise RuntimeError(out+' '+q.stderr.strip())
 return q.returncode,out
def adb(*args,sec=10,check=True):
 return invoke([A,'-d',*args],sec,check)[1]
def fb(*args,sec=12,check=True):
 return invoke([F,'-s',ID,*args],sec,check,True)
def shell(s,sec=12):return adb('shell',s,sec=sec)
def fast_present():
 try:
  code,out=invoke([F,'devices'],4,False)
  return code==0 and bool(re.fullmatch(re.escape(ID)+r'\s+fastboot',out))
 except subprocess.TimeoutExpired:return False
def fbvar(k):
 c,o=fb('getvar',k)
 m=re.search(r'(?m)^'+re.escape(k)+r':\s*(\S+)',o)
 need(bool(m),'missing fastboot variable '+k)
 return m.group(1)
def read_part(n):
 out=shell(f'sha256sum /dev/block/by-name/{n}',sec=24).split()
 need(bool(out) and bool(re.fullmatch('[a-f0-9]{64}',out[0])),n+' sha256 malformed')
 return out[0]
def last():
 s=shell('getprop ro.boot.serialno; getprop sys.boot_completed; getprop ro.boot.slot_suffix; getprop ro.adb.secure; id -u; cat /proc/sys/kernel/random/boot_id; cat /proc/cmdline; cat /sys/class/udc/a600000.usb/state')
 q=s.splitlines()
 need(len(q)==8 and q[:5]==[ID,'1','_a','1','0'],'Android identity/root/slot/auth guard')
 return dict(boot=q[5],cmdline=q[6],udc=q[7])
def power():
 out=shell('dumpsys battery | grep -E "^[[:space:]]*(level|voltage):"')
 level=re.search(r'level:\s*(\d+)',out); mv=re.search(r'voltage:\s*(\d+)',out)
 need(bool(level) and bool(mv) and int(level.group(1))>=40 and int(mv.group(1))>=3650,'battery safety floor')
 return int(level.group(1)),int(mv.group(1))
def preflight(sha):
 need(re.fullmatch('[a-f0-9]{64}',sha) and p.stat().st_size==100663296,'candidate identity or size')
 with p.open('rb') as f:need(hashlib.file_digest(f,'sha256').hexdigest()==sha,'candidate changed')
 cur=last()
 need(cur['udc']=='configured','control not functional')
 need('usb_f_fs.tb371fc_adb_keepawake=1' not in cur['cmdline'].split(),'candidate already live; do not reboot twice')
 for n,v in [('boot_a',base_boot),('dtbo_a',base_dtbo),('recovery_a',base_recovery)]:
  need(read_part(n)==v,n+' readback differs from guarded basis')
 pct,mv=power()
 log('preflight-ok',battery_pct=pct,battery_mv=mv,boot_hash=base_boot,recovery_hash=base_recovery,candidate=sha)
 return cur
def tempboot(sha):
 cur=preflight(sha)
 log('temporary-boot-intent-only')
 adb('reboot','bootloader',sec=15)
 end=time.monotonic()+45
 while time.monotonic()<end and not fast_present():time.sleep(1)
 need(fast_present(),'no matching fastboot, no boot or flash sent')
 need(fbvar('serialno')==ID and fbvar('product')=='spinel' and fbvar('current-slot')=='a','fastboot identity/product/slot mismatch')
 ms=int(fbvar('max-download-size'),0)
 need(ms>=p.stat().st_size,'fastboot download limit below candidate size')
 code,out=fb('boot',str(p),sec=75,check=False)
 if code!=0 or re.search(r'(?i)\bFAILED\b',out):
  log('fastboot-temporary-boot-unsupported',details=out[-500:])
  if fast_present():
   fb('reboot')
   log('rebooted-existing-installed-r2')
  raise RuntimeError('temporary boot failed; no partitions changed')
 log('fastboot-boot-ack-no-partition-write',details=out[-500:])
 end=time.monotonic()+150
 while time.monotonic()<end:
  try:
   s=last()
   if s['boot']!=cur['boot'] and 'usb_f_fs.tb371fc_adb_keepawake=1' in s['cmdline'].split():
    need(read_part('boot_a')==base_boot,'on-disk boot unexpectedly changed')
    log('temporary-R3-boot-confirmed',udc=s['udc']); return
  except (RuntimeError,subprocess.TimeoutExpired):pass
  if fast_present():
   log('returned-to-fastboot-without-candidate')
   fb('reboot')
   log('rebooted-existing-installed-r2')
   raise RuntimeError('candidate did not stay in Android')
  time.sleep(2)
 log('android-r3-not-confirmed',next='owner unlock or verify physical state; no writes')
def main():
 need(len(sys.argv)==3 and sys.argv[1] in ('preflight','tempboot'),'usage: preflight|tempboot <expected sha256>')
 with (root/'dot-adsp-nativefw-7/board-owner.lock').open('a+b') as lock:
  lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
  if sys.argv[1]=='preflight':preflight(sys.argv[2])
  else:tempboot(sys.argv[2])
if __name__=='__main__':main()
