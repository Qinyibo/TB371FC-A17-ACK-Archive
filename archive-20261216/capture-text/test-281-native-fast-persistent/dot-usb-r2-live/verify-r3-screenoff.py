#!/usr/bin/env python3
"""Measure wired R3 only after temporary boot is independently confirmed."""
import pathlib,subprocess,time,json,re,msvcrt
a=r'D:\TB371FC\platform-tools\adb.exe'
root=pathlib.Path(r'D:\capture\test-281-native-fast-persistent')
def sh(cmd):
 q=subprocess.run([a,'-d','shell',cmd],capture_output=True,encoding='utf-8',errors='replace',timeout=9,creationflags=subprocess.CREATE_NO_WINDOW)
 if q.returncode:raise RuntimeError(q.stderr or str(q.returncode))
 return q.stdout.strip()
def log(k,**kw):
 item=dict(t=time.time(),event=k,**kw)
 with (root/'dot-usb-r2-live/usb-r3-screenoff-proof.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(item)+'\n')
 print(k,kw,flush=True)
def sample():
 out=sh('getprop ro.boot.serialno; cat /proc/sys/kernel/random/boot_id; getprop sys.boot_completed; id -u; cat /sys/class/udc/a600000.usb/state; dumpsys power | grep -m 1 mWakefulness=; dmesg | grep -c "PM: suspend entry"; grep "^tb371fc-usb-adb" /sys/kernel/debug/wakeup_sources 2>/dev/null || true')
 r=out.splitlines()
 if len(r)<7 or r[0]!='TB371FC-UNIT-A' or r[2:4]!=['1','0']:raise RuntimeError('lost correct USB-root identity')
 return dict(boot=r[1],udc=r[4],power=r[5].strip(),suspend=int(r[6]),wake=r[7] if len(r)>7 else None)
with (root/'dot-adsp-nativefw-7/board-owner.lock').open('a+b') as lk:
 lk.seek(0);msvcrt.locking(lk.fileno(),msvcrt.LK_NBLCK,1)
 if 'usb_f_fs.tb371fc_adb_keepawake=1' not in sh('cat /proc/cmdline').split():raise RuntimeError('not R3; do not switch off the screen')
 base=sample()
 if base['udc']!='configured' or base['power']!='mWakefulness=Awake':raise RuntimeError('initial wired transport or display precondition failed')
 log('wired-r3-before-screen-off',**base)
 try:
  sh('input keyevent 223')
  start=time.monotonic()
  for delay in (4,30,60,120,180,240,305):
   time.sleep(max(0,start+delay-time.monotonic()))
   s=sample()
   log('screen-off-usb-sample',elapsed=round(time.monotonic()-start,2),**s)
   if not (s['boot']==base['boot'] and s['power']=='mWakefulness=Asleep' and s['udc']=='configured' and s['suspend']==base['suspend']):
    raise RuntimeError('screen-off ADB acceptance failed: changed boot, display, UDC, or suspend entry')
  log('screen-off-usb-5min-verified')
 finally:
  try:
   if sh('getprop ro.boot.serialno')=='TB371FC-UNIT-A':sh('input keyevent 224')
  except (RuntimeError,subprocess.TimeoutExpired):pass
