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
 return [hashlib.sha256(xml.encode()).hexdigest()[:12],sorted(set(re.findall(r'package="(com\.android\.[a-z0-9]+|org\.lineageos\.jelly\.dev)"',xml)))]
def event(cmd):
 v=sh("cat /proc/uptime && "+cmd+" && cat /proc/uptime")
 return [float(x.split()[0]) for x in v.splitlines() if re.fullmatch(r'[\d.]+ [\d.]+',x)]
name=sys.argv[1]
check()
pre=state()
if 'cur=1840x2944' not in pre or 'com.android.launcher3' not in pre: raise RuntimeError(pre[:150])
print(pre[:410],flush=True)
cfg=Path('gpu-p0b01/wait.pb').read_bytes()
home='input keyevent KEYCODE_HOME'
settings='am start -W -a android.settings.SETTINGS'
def record(group,i,cmd):
 check()
 start,end=event(cmd)
 mark=scene()
 info=[group,i,start,end,mark]
 print(info,flush=True)
 with open(name+'.jsonl','a') as out:out.write(json.dumps(info)+'\n')
target=sys.argv[2]
def prepare():
 if target=='recents':
  sh(home)
  if 'com.android.launcher3' not in scene()[1]:raise RuntimeError('home not ready')
 elif target=='switch':
  sh('am start -W -n org.lineageos.jelly.dev/org.lineageos.jelly.MainActivity && '+settings)
  if 'com.android.settings' not in sh('dumpsys window displays | grep mCurrentFocus'):raise RuntimeError('focus')
 else: raise ValueError(target)
cmd={'recents':'input keyevent KEYCODE_APP_SWITCH','switch':'input swipe 350 2920 1510 2920 260'}[target]
pkg={'recents':'com.android.launcher3','switch':'org.lineageos.jelly.dev'}[target]
prepare()
sh(cmd)
if pkg not in scene()[1]:raise RuntimeError('warmup')
if target=='recents':prepare()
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
  dst=sh('su 0 mktemp /dev/tb-perf.XXXXXXXX')
  if not re.fullmatch(r'/dev/tb-perf\.[A-Za-z0-9]{8}',dst):raise ValueError(dst)
  rec=sp.Popen(adb+['shell','-T','su 0 simpleperf record -a -e cpu-clock:k -f 499 --include-thread-name kworker --clockid boottime --start_profiling_fd 1 --duration 14 --call-graph fp -o '+dst],stdout=sp.PIPE,stderr=sp.PIPE)
  if rec.stdout.read(7)!=b'STARTED':raise RuntimeError(rec.stderr.read()[-360:])
  for i in range(1,4):
   if target=='switch' or i!=1: prepare()
   record(target,i,cmd)
   if pkg not in sh('dumpsys window displays | grep mCurrentFocus'):raise RuntimeError('unexpected activity')
  Path(name+'.end').write_text(state(),encoding='utf8')
 finally:
  sh(home)
  sh('input keyevent KEYCODE_SLEEP')
  if 'rec' in globals():
   if rec.wait(timeout=24)!=0:
    sh('su 0 rm '+dst)
    raise RuntimeError(rec.stderr.read()[-365:])
   print(rec.stderr.read()[-245:])
   sample=sp.check_output(adb+['exec-out','su 0 cat '+dst],timeout=15)
   if hashlib.sha256(sample).hexdigest()!=sh('su 0 sha256sum '+dst).split()[0]:raise ValueError('hash')
   with open(name+'.perf','xb') as store:store.write(sample)
   sh('su 0 rm '+dst)
  code=proc.wait(timeout=100)
  print('trace exit',code,proc.stderr.read()[-220:])
  if code:raise RuntimeError(code)
with open(name+'.b64','rb') as src, open(name+'.pftrace','xb') as out:
 base64.decode(src,out)
