from r3device import *
from threading import Event
import concurrent.futures as cf
name,scene,variant=sys.argv[1:]
check(scene in ['backhome','page','jelly','recents','cam','switch'],'scene')
check(variant in ['u','b','ub','a'],'variant')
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
 cfg=base64.b64encode(Path('p0.pb').read_bytes()).decode()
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
 vote='u' in variant
 boost='b' in variant
 script='set -eo pipefail; p='+ctl+'; orig=$(cat $p); test "$orig" = 0.00; '
 if vote:script+='trap \'echo "$orig" > $p\' EXIT; echo 30 > $p; test "$(cat $p)" = 30.00; '
 script+='echo ready; while read -t 2 op; do case $op in t) service call android.hardware.power.IPower/default 3 i32 0 i32 150 ;; q) exit 0 ;; s) ;; *) exit 3 ;; esac; cat /proc/uptime /dev/cpuctl/{top-app,foreground}/cpu.uclamp.min /sys/devices/system/cpu/cpufreq/policy*/scaling_{min,cur}_freq /sys/class/devfreq/3d00000.gpu/{min,cur}_freq /sys/class/power_supply/mm8013/current_now | tr "\\n" " "; echo; done; exit 4'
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
     send('t' if boost else 's')
     if boost:
      resp=proc.stdout.readline().strip()
      check(resp.startswith('Result: Parcel('),resp)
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
   check(sh('cat '+ctl)=='0.00','restore clamp')
 return a,b
verify()
try:
 check(not sh('getprop vendor.minigbm.debug'),'UBWC')
 def prep(g):
  if g=='switch':sh('am start -W -n org.lineageos.jelly.dev/org.lineageos.jelly.MainActivity')
  if g=='recents':sh('input keyevent HOME');check('com.android.launcher3' in ready(),'home')
  else:
   sh('am start -W -a android.settings.SETTINGS')
   check('com.android.settings' in sh('dumpsys window displays | grep mCurrentFocus'),'settings')
 acts=[('backhome','input swipe 920 2930 920 1160 240'),('recents','input keyevent KEYCODE_APP_SWITCH'),('switch','input swipe 350 2920 1510 2920 260')]
 for g,c in acts:
  prep(g);sh(c);check(('org.lineageos.jelly.dev' if g=='switch' else 'com.android.launcher3') in ready(),'warm')
 d=display()
 check('8500000 ns' in str(d) and '144.00 Hz' in str(d),'mode')
 log(name+'.state',[snap(),groups(),d])
 proc=trace()
 for j,(g,c) in enumerate(acts):
  prep(g)
  a,b=trial(j+1,c)
  s=ready(); check(('org.lineageos.jelly.dev' if g=='switch' else 'com.android.launcher3') in s,g)
  log(name+'.jsonl',[g,1,a,b,hashlib.sha256(s.encode()).hexdigest()[:12]])
  print(g,a,b)
 idle(5-(float(sh('cat /proc/uptime').split()[0])-b))
 log(name+'.idle',[snap(),groups(),display()])
finally:
 try:sh('input keyevent HOME')
 finally:sh('input keyevent KEYCODE_SLEEP')
check(proc.wait(timeout=25)==0,proc.stderr.read())
with open(name+'.b64','rb') as src,open(name+'.pftrace','xb') as dst:base64.decode(src,dst)
