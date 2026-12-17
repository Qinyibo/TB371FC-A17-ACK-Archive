import subprocess as sp,sys,time,hashlib,json,re,base64
from pathlib import Path
adb=['D:/TB371FC/platform-tools/adb.exe','-s','TB371FC-UNIT-A']
def sh(cmd):
 return sp.check_output(adb+['shell',cmd],timeout=16).decode('utf8','replace').replace('\r','').strip()
def state():
 return sh("dumpsys window displays | grep -E 'mCurrentFocus=|init='; dumpsys SurfaceFlinger | grep 'activeMode=' | head -n 1; cat /sys/class/power_supply/mm8013/{temp,current_now,voltage_now,capacity}; settings get system screen_brightness; settings get secure navigation_mode; settings get global animator_duration_scale; settings get global transition_animation_scale; settings get global window_animation_scale")
def check():
 if 'deviceLocked=0' not in sh("dumpsys trust | grep -o 'deviceLocked=.' | head -n 1"): raise RuntimeError("locked")
def scene():
 xml=sh('uiautomator dump /proc/self/fd/1 | cat')
 if '<hierarchy' not in xml: raise RuntimeError('hierarchy unavailable')
 return [hashlib.sha256(xml.encode()).hexdigest()[:12],sorted(set(re.findall(r'package="(com.android.[a-z0-9]+)"',xml)))]
def event(cmd):
 v=sh("cat /proc/uptime && "+cmd+" && cat /proc/uptime")
 return [float(x.split()[0]) for x in v.splitlines() if re.fullmatch(r'[\d.]+ [\d.]+',x)]
name=sys.argv[1]
check()
pre=state()
if 'cur=1840x2944' not in pre or 'com.android.launcher3' not in pre: raise RuntimeError(pre[:150])
print(pre[:410],flush=True)
cfg=Path('frames56.pb').read_bytes()
home='input keyevent KEYCODE_HOME'
settings='am start -W -a android.settings.SETTINGS'
def record(group,i,cmd):
 check()
 start,end=event(cmd)
 mark=scene()
 info=[group,i,start,end,mark]
 print(info,flush=True)
 with open(name+'.jsonl','a') as out:out.write(json.dumps(info)+'\n')
with open(name+'.b64','xb') as out:
 command="set -o pipefail; echo "+base64.b64encode(cfg).decode()+" | base64 -d | perfetto -c - --notify-fd 2 -o - | base64"
 proc=sp.Popen(adb+['shell','-T',command],stdout=out,stderr=sp.PIPE)
 log=bytearray()
 while len(log)<6000:
  c=proc.stderr.read(1)
  if c==b'\0':break
  if not c: raise RuntimeError(log[-480:])
  log.extend(c)
 else: raise RuntimeError(log[-480:])
 Path(name+'.state').write_text(pre,encoding='utf8')
 print('trace ready',flush=True)
 try:
  gpu='/sys/class/devfreq/3d00000.gpu/polling_interval'
  if sh('cat '+gpu)!='50': raise RuntimeError('polling baseline')
  sh("su 0 sh -c 'echo 10 > "+gpu+"'")
  if sh('cat '+gpu)!='10': raise RuntimeError('polling not accepted')
  sh(home)
  for i in range(4):
   record('page',i,'input swipe 1500 1450 270 1450 310 && input swipe 270 1450 1500 1450 310')
  for i in range(4):
   sh(settings)
   record('backhome',i,'input swipe 920 2930 920 1160 240')
  for i in range(4):
   record('recents',i,'input keyevent KEYCODE_APP_SWITCH')
   sh(home)
  for i in range(4):
   record('shade',i,'input swipe 915 3 915 2190 355 && input swipe 915 2200 915 12 355')
  sh(settings)
  for i in range(4):
   record('settings',i,'input swipe 1330 2340 1330 800 300 && input swipe 1330 800 1330 2340 300')
  sh(home)
  Path(name+'.end').write_text(state(),encoding='utf8')
 finally:
  sh("su 0 sh -c 'echo 50 > "+gpu+"'")
  if sh('cat '+gpu)!='50': raise RuntimeError('restore failed')
  sh(home)
  code=proc.wait(timeout=100)
  print('trace exit',code,proc.stderr.read()[-220:])
  if code:raise RuntimeError(code)
with open(name+'.b64','rb') as src, open(name+'.pftrace','xb') as out:
 base64.decode(src,out)
