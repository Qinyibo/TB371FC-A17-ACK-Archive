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
cfg=Path('light.pb').read_bytes()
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

  if sh('wm user-rotation')!='free' or sh('settings get system user_rotation')!='0':raise RuntimeError('unexpected rotation')
  for rot in (1,0):
   sh('wm user-rotation lock '+str(rot))
   if 'com.android.launcher3' not in scene()[1]: raise RuntimeError('home lost')
   w,h=(2944,1840) if rot==1 else (1840,2944)
   cmd=f'input swipe {w*4//5} {h//2} {w//5} {h//2} 300 && input swipe {w//5} {h//2} {w*4//5} {h//2} 300'
   sh(cmd)
   for i in range(1,4):
    record('landscape' if rot else 'page',i,cmd)
   Path(name+str(rot)+'.mode').write_text(state(),encoding='utf8')
 finally:
  sh('wm user-rotation lock 0 && wm user-rotation free')
  code=proc.wait(timeout=100)
  print('trace exit',code,proc.stderr.read()[-220:])
  if code:raise RuntimeError(code)
with open(name+'.b64','rb') as src, open(name+'.pftrace','xb') as out:
 base64.decode(src,out)
