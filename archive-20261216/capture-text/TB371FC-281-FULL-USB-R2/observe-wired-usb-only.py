import json,re,subprocess,time
from pathlib import Path
R=Path(r"D:\capture\test-281-native-fast-persistent\dot-usb-r2-live")
P=r"D:\TB371FC\platform-tools\adb.exe"
def log(event,**kw):
 with (R/"wired-windows-proof.jsonl").open("a",encoding="utf8") as f: f.write(json.dumps(dict(event=event,t=time.time(),**kw))+"\n")
 print(event,kw,flush=True)
def cmd(x,timeout=7):
 c=subprocess.run([P,"-P","5037","-d",*x],capture_output=True,text=True,timeout=timeout,creationflags=subprocess.CREATE_NO_WINDOW)
 return c.returncode,c.stdout.splitlines(),c.stderr.strip()
start=time.monotonic()
while time.monotonic()-start<170:
 s=(R/"events.jsonl").read_text() if (R/"events.jsonl").exists() else ""
 if '"event": "STOP"' in s: raise SystemExit("Main runner stopped")
 if '"event": "boot-1-requested"' in s: break
 time.sleep(2)
else: raise SystemExit("No boot marker")
last=None;good=0;completed=False;end=time.monotonic()+110
while time.monotonic()<end:
 try:
  rc,v,e=cmd(["shell","getprop ro.boot.serialno; getprop sys.boot_completed; getprop init.svc.adbd; getprop sys.usb.ffs.ready; cat /config/usb_gadget/tb371fc-diag/UDC; cat /proc/sys/kernel/random/boot_id; id -u"])
 except subprocess.TimeoutExpired:
  rc,v,e=1,[],"adb command timed out"
 if rc==0 and len(v)==7 and v[:5]==["TB371FC-UNIT-A","1","running","1","a600000.usb"] and re.fullmatch(r"[a-f0-9-]{36}",v[5]) and v[6].isdigit():
  good=good+1 if last==v[5] else 1
  last=v[5]
  log("android-wired-direct-sample",boot_id=v[5],uid=v[6],consecutive=good)
  if good>=5:
   log("android-wired-direct-pass",usb_only_adb_flag="-d",consecutive=good)
   # The main runner owns the partition rollback. This only returns to its verified bootloader.
   data=(R/"events.jsonl").read_text()
   if '"event": "android-wired-pass-1"' not in data and '"event": "boot-2-requested"' not in data:
    rc,_,err=cmd(["reboot","bootloader"],12)
    log("return-request-for-main-runner",code=rc,error=err)
   completed=True
   break
 else:
  if rc and "unauthorized" in e.lower(): log("authorization-needed",error=e)
  else: log("android-wired-wait",status=(str(v[1:5]) if v else e))
  good=0
 time.sleep(3)
if not completed: log("android-wired-direct-not-proven")

