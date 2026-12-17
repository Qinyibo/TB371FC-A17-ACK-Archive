import contextlib,hashlib,importlib.util,json,os,re,subprocess,sys,time
from pathlib import Path
import msvcrt
ROOT=Path(r"D:\capture")
ARCH=ROOT/"TB371FC-281-FULL-USB-R2"
OUT=ROOT/"test-281-native-fast-persistent"/"dot-usb-r2-live"
OUT.mkdir(exist_ok=False)
s=importlib.util.spec_from_file_location("gates",ARCH/"Install-TB371FC.py")
g=importlib.util.module_from_spec(s);s.loader.exec_module(g)
ID="TB371FC-UNIT-A"
ADB=r"D:\TB371FC\platform-tools\adb.exe"; FB=r"D:\TB371FC\platform-tools\fastboot.exe"
class Lab(g.Runner):
 def __init__(self):
  self.serial=ID;self.adb=ADB;self.fastboot=FB
 def cmd(self,argv,limit=18,stdin=None,stdout=None):
  # Never open consoles on Windows, even for the short enumeration checks.
  flags=subprocess.CREATE_NO_WINDOW
  p=subprocess.run(argv,stdin=stdin,stdout=subprocess.PIPE if stdout is None else stdout,stderr=subprocess.PIPE,timeout=limit,creationflags=flags)
  err=p.stderr.decode(errors="replace").strip()
  if p.returncode or re.search(r'(?mi)^\s*(?:FAILED|fastboot:\s*error:)',err):
   raise RuntimeError(f'{Path(argv[0]).name} exit={p.returncode} {err}')
  return (p.stdout or b'').decode(errors='replace').strip(),err
 def a(self,*args,stdin=None,stdout=None,limit=120):
  return self.cmd([ADB,"-P","5037","-s",ID,*args],limit=limit,stdin=stdin,stdout=stdout)[0]
a=Lab()
oldsys=ROOT/"test-186-ufs-recovery-audit"/"system.img"
candsys=ARCH/"system.img"
oldboot=ROOT/"test-214-ack-normal-boot-full"/"boot-a-before.img"
olddt=ROOT/"test-195-normal-boot-dtbo-readback"/"dtbo-a-original.img"
cboot=ARCH/"boot-normal-a.img";cdt=ARCH/"dtbo-a.img"
size=1735544832
orig="688c8152d360d0895142d538e83107a4445abfefacc57ef1df8eff0ecddfa4c9"
candidate="634eb25a6e2e3fa866da8658a560e6e3edf41d00b3d88f386a4039a40bc1b856"
ven="f0aa7f96c915b6d01731d05f4722cba157a06dbbb1970550b9fb24b7b1886c76"
boot="123f86d1650656ad2581687d59d5bc587b3948d6852ed8e667415dc501833626"
dt="d82c51b5b85c8a9c7d8a163d4fc24e61f7abbd93f5728a7235dcfb809e3b8b17"
rec="2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7"
cb="36ff107a7c043879fe9700fb951906bf3ca651b6df906bcd85defb5f1664225f"
cd="c1000d95b0177df0f52b93a941352b42a6aaf6c8c64c2b4653778ac26cedd372"
def mark(k,**v):
 with (OUT/"events.jsonl").open("a",encoding="utf8") as f:
  f.write(json.dumps(dict(t=time.time(),event=k,**v))+"\n")
 print(k,v,flush=True)
def require(ok,msg):
 if not ok: raise RuntimeError(msg)
def fastwait(seconds=65):
 end=time.monotonic()+seconds
 while time.monotonic()<end:
  data,_=a.cmd([FB,"devices"],limit=4)
  if re.fullmatch(ID+r"\s+fastboot",data):
   a.bootloader()
   require(a.var("serialno")==ID,"wrong Fastboot serial")
   return
  time.sleep(1)
 raise RuntimeError("no same-device Fastboot")
def rcheck():
 data,_=a.cmd([ADB,"-P","5037","devices","-l"],limit=4)
 require(re.search(r"(?m)^"+ID+r"\s+recovery\b",data),"expected same-device TWRP")
 bid=g.recovery(a)
 for n,h in (("recovery_a",rec),):
  require(g.hash_remote(a,"/dev/block/bootdevice/by-name/"+n,104857600)==h,"wrong recovery hash")
 return bid
def ensure_unmounted():
 a.a("shell",g.script("if grep -q ' /metadata ' /proc/mounts; then umount /metadata; fi; ! grep -q ' /data ' /proc/mounts; ! grep -q ' /metadata ' /proc/mounts"))
def flash(part,p):
 v=a.f("flash",part,str(p))
 require(re.search(r"Writing '"+part+r"'\s+OKAY","\n".join(v)),f"no Flash ack {part}")
def wired():
 data,_=a.cmd([ADB,"-P","5037","devices","-l"],limit=4)
 rows=[l.split() for l in data.splitlines() if re.search(r"\busb:",l)]
 # A lab identity over USB may use its Android diagnostic label or the physical serial.
 for l in rows:
  if len(l)<2 or not re.fullmatch(r"TB371FC-LINUX618-DIAG|TB371FC-UNIT-A",l[0]): continue
  if l[1]=='recovery': continue
  if l[1]!="device": return None,l[1]
  try:
   cmd="getprop ro.boot.serialno; getprop sys.boot_completed; getprop init.svc.adbd; getprop sys.usb.ffs.ready; cat /config/usb_gadget/tb371fc-diag/UDC; cat /proc/sys/kernel/random/boot_id"
   x,_=a.cmd([ADB,"-P","5037","-s",l[0],"shell",cmd],limit=5)
   fields=x.splitlines()
   if len(fields)==6 and fields[0]==ID and fields[1:5]==["1","running","1","a600000.usb"] and re.fullmatch(r"[a-f0-9-]{36}",fields[5]):
    return (l[0],fields[5]),"qualified"
  except (RuntimeError,subprocess.TimeoutExpired): pass
 return None,"no qualified wired Android shell"
def observe():
 result=[];end=time.monotonic()+120
 while time.monotonic()<end:
  w,state=wired()
  if w:
   if not result or w==result[-1]: result.append(w)
   else: result=[w]
   if len(result)>=5: return w
  else: result.clear()
  mark("adb-observe",status=state,consecutive=len(result))
  time.sleep(3)
 return None
def rollback(lab=None):
 if lab:
  try: a.cmd([ADB,"-P","5037","-s",lab,"reboot","bootloader"],limit=10)
  except Exception as e: mark("rollback-request-warning",reason=str(e))
 else:
  seen,_=a.cmd([ADB,"-P","5037","devices","-l"],limit=4)
  if re.search(r"(?m)^"+ID+r"\s+recovery\b",seen):
   a.a("reboot","bootloader",limit=12)
 fastwait(460)
 flash("boot_a",oldboot);flash("dtbo_a",olddt)
 a.f("reboot","recovery")
 end=time.monotonic()+85;b=None
 while time.monotonic()<end:
  seen,_=a.cmd([ADB,"-P","5037","devices","-l"],limit=4)
  if re.search(r"(?m)^"+ID+r"\s+recovery\b",seen): b=rcheck();break
  time.sleep(2)
 require(b,"no TWRP for original system restore")
 ensure_unmounted()
 g.write(a,"system_a",(oldsys,size,orig),b)
 require(g.hash_remote(a,"/dev/block/bootdevice/by-name/boot_a",100663296)==boot,"boot rollback hash")
 require(g.hash_remote(a,"/dev/block/bootdevice/by-name/dtbo_a",25165824)==dt,"DTBO rollback hash")
 mark("rollback-verified",system=orig,boot=boot,dtbo=dt,recovery=rec)
def main():
 for p,n,h in [(oldsys,size,orig),(candsys,size,candidate),(oldboot,100663296,boot),(olddt,25165824,dt),(cboot,100663296,cb),(cdt,25165824,cd)]:
  require(p.stat().st_size==n and g.digest(p)==h,"host file mismatch "+p.name)
 b=rcheck()
 require(g.hash_remote(a,"/dev/block/bootdevice/by-name/boot_a",100663296)==boot,"already modified boot")
 require(g.hash_remote(a,"/dev/block/bootdevice/by-name/dtbo_a",25165824)==dt,"already modified dtbo")
 require(g.hash_remote(a,"/dev/block/mapper/system_a",size)==orig and g.hash_remote(a,g.SUPER_PATH,size,g.LOGICAL["system_a"][1])==orig,"actual original system prefix not exact")
 require(g.hash_remote(a,"/dev/block/mapper/vendor_a",541409280)==ven,"vendor mismatch")
 ensure_unmounted()
 mark("ready",guard="exact original system twice, original boot/dtbo/TWRP; no userdata, metadata or vbmeta changes")
 active=False;lab=None
 try:
  active=True
  g.write(a,"system_a",(candsys,size,candidate),b)
  mark("system-r2-verified")
  a.a("reboot","bootloader",limit=15);fastwait()
  flash("dtbo_a",cdt);flash("boot_a",cboot)
  a.f("reboot")
  mark("boot-1-requested")
  first=observe()
  if first:
   lab=first[0]
   mark("android-wired-pass-1",samples=5)
   a.cmd([ADB,"-P","5037","-s",lab,"reboot"],limit=12)
   mark("boot-2-requested")
   second=observe()
   if second and second[1]!=first[1]:
    lab=second[0];mark("android-wired-pass-2",samples=5,new_boot_id=True)
   else: mark("android-wired-2-not-proven")
  else:
   mark("android-wired-not-proven",next="wait for timed Fastboot or physical recovery")
 finally:
  if active:
   rollback(lab)
with (ROOT/"test-281-native-fast-persistent"/"dot-adsp-nativefw-7"/"board-owner.lock").open("r+b") as lock:
 msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
 try: main()
 except Exception as err:
  mark("STOP",reason=str(err))
  raise
 finally:
  lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)

