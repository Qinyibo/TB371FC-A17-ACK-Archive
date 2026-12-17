from p01device import *
from threading import Event
import concurrent.futures as cf
name,scene,variant,hz=sys.argv[1:5]
test=sys.argv[5] if len(sys.argv)>5 else 'native'
check(test in ('native','ctrl','cache'),'mode')
ns=5944444 if test=='ctrl' else 8500000
if hz!='48':
 sh(f'settings put system peak_refresh_rate {hz}.0 && settings put system min_refresh_rate {hz}.0')
target='144' if hz=='48' else hz
check(scene in ['backhome','page','jelly','recents','cam','switch'],'scene')
check(variant=='a','native only')
def idle(sec):
 t=time.monotonic()+sec
 Event().wait(max(0,t-time.monotonic()))
def ready():
 tree=sh('uiautomator dump /proc/self/fd/1 | cat')
 check('</hierarchy>' in tree,'no hierarchy')
 return tree
def verify():
 check('deviceLocked=0' in sh('dumpsys trust'),'locked')
 check('cur=1840x2944' in sh('dumpsys window displays'),'orientation')
def trace():
 cfg=base64.b64encode(Path('r3draw.pb').read_bytes()).decode()
 command="set -o pipefail; echo "+cfg+" | base64 -d | perfetto -c - --notify-fd 2 -o - | base64"
 with open(name+'.b64','xb') as out:
  proc=sp.Popen(adb+['shell','-T',command],stdout=out,stderr=sp.PIPE)
 data=bytearray()
 while len(data)<6000:
  c=proc.stderr.read(1)
  if c==b'\0':return proc
  if not c:raise RuntimeError(data[-480:])
  data.extend(c)
 raise RuntimeError(data[-480:])
def event(cmd):
 data=sh('cat /proc/uptime && '+cmd+' && cat /proc/uptime')
 a,b=[float(x.split()[0]) for x in data.splitlines() if re.fullmatch(r'[\d.]+ [\d.]+',x)]
 return a,b
def trial(i,cmd):
 ctl='/dev/cpuctl/top-app/cpu.uclamp.min'
 script='set -eo pipefail; echo ready; while read -t 2 op; do case $op in q) exit 0 ;; s) ;; *) exit 3 ;; esac; cat /proc/uptime /dev/cpuctl/{top-app,foreground}/cpu.uclamp.min /sys/devices/system/cpu/cpufreq/policy*/scaling_{min,cur}_freq /sys/class/devfreq/3d00000.gpu/{min,cur}_freq /sys/class/power_supply/mm8013/current_now | tr "\\n" " "; echo; done; exit 4'
 with cf.ThreadPoolExecutor(max_workers=1) as pool:
  with sp.Popen(adb+['shell','-T','su 0 sh -c '+shlex.quote(script)],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,text=True) as proc:
   def send(op):
    proc.stdin.write(op+'\n');proc.stdin.flush()
   check(proc.stdout.readline().strip()=='ready','vote failed')
   start=time.monotonic()
   act=pool.submit(event,cmd)
   samples=[]
   stop=None
   k=0
   try:
    while time.monotonic()-start<1.5:
     if act.done() and stop is None:
      a,b=act.result()
      stop=time.monotonic()+.45
     if stop and time.monotonic()>=stop:break
     send('s')
     sample=proc.stdout.readline().strip()
     check(len(sample.split())==13,sample)
     samples.append(sample)
     k+=1
     target=start+.100*k
     if stop:target=min(stop,target)
     Event().wait(max(0,target-time.monotonic()))
    check(stop is not None,'missing release')
   finally:
    send('q')
    check(proc.wait(timeout=3)==0,proc.stderr.read())
   log(name+'.votes',[i,samples,snap()])
   print('after',sh('cat '+ctl),flush=True)
 return a,b

import xml.etree.ElementTree as ET
def state():
 x=ready()
 check('com.android.launcher3' in x,'launcher')
 nodes=list(ET.fromstring(x[:x.index('</hierarchy>')+12]).iter('node'))
 grid=[t for t in nodes if t.get('resource-id','').endswith('/apps_list_view')]
 if not grid:return ['home']
 icons=[t.get('bounds') for t in grid[0].iter('node') if t.get('resource-id','').endswith('/icon')]
 return ['drawer',grid[0].get('scrollable'),len(icons),icons]
acts=[('open','input swipe 920 2220 920 560 270','drawer'),('up','input swipe 920 2120 920 480 170','drawer'),('down','input swipe 920 640 920 2360 210','home')]
verify()
def budget(t):
 check(root(f'service call SurfaceFlinger 1047 i64 {t} i64 {t} i64 12888888')=='Result: Parcel(NULL)','1047')
def cache(enable):
 check(root(f'service call SurfaceFlinger 1040 i32 {int(enable)}')=='Result: Parcel(NULL)','1040')
 report=sh('dumpsys SurfaceFlinger --planner')
 Path(name+('.on' if enable else '.off')).write_text(report,encoding='utf8')
 check(('Planner info for display' if enable else 'Planner is disabled') in report,'planner')
try:
 check(not sh('getprop vendor.minigbm.debug'),'UBWC')
 if test=='ctrl':budget(ns)
 if test=='cache':cache(True)
 sh('input keyevent HOME')
 check(state()[0]=='home','home before warmup')
 for g,c,t in acts:
  sh(c);s=state();print('warm',g,s[:3],flush=True);check(s[0]==t,s)
 def logmode(ext):
  d=display()
  check(f'vsyncRate={target}.00 Hz' in str(d) and f'renderRate={hz}.00 Hz' in sh('dumpsys SurfaceFlinger') and str(d).count(str(ns)+' ns')==3,'mode')
  if test=='cache':Path(name+ext+'.planner').write_text(sh('dumpsys SurfaceFlinger --planner'),encoding='utf8')
  log(name+ext,[snap(),groups(),d,sh('settings get system screen_brightness; settings get global animator_duration_scale; settings get global window_animation_scale; settings get global transition_animation_scale')])
 logmode('.state')
 p=trace()
 for i in range(1,4):
  for j,(g,c,t) in enumerate(acts):
   a,b=trial(i*10+j,c)
   s=state()
   log(name+'.jsonl',[g,i,a,b,s])
   print(g,i,a,b,s[:3],flush=True)
   check(s[0]==t,s)
 idle(5-(float(sh('cat /proc/uptime').split()[0])-b))
 logmode('.idle')
finally:
 if test=='cache':cache(False)
 if test=='ctrl':budget(8500000)
 sh('settings put system peak_refresh_rate 144.0 && settings put system min_refresh_rate 144.0')
check(p.wait(timeout=30)==0,p.stderr.read())
with open(name+'.b64','rb') as src,open(name+'.pftrace','xb') as dst:base64.decode(src,dst)

