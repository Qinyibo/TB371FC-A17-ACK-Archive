from p0device import *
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
def run():
 check(sh('getprop vendor.minigbm.debug')=='','ubwc')
 check(sh('getprop ro.boot.slot_suffix')=='_a' and sh('getprop ro.product.device')=='tb371fc','product')
 check(not Path(name+'.jsonl').exists(),'duplicate')
 cam=scene=='cam'
 if cam:
  check('deviceLocked=1' in sh('dumpsys trust'),'unlocked')
 else:verify()
 home='input keyevent KEYCODE_HOME'
 try:
  if cam:
   sh('input keyevent KEYCODE_WAKEUP')
   sh('am start -W -a android.media.action.STILL_IMAGE_CAMERA_SECURE')
   xml=ready()
   check('mode_options_toggle' in xml,'camera options')
   cmd='input tap 1730 2470'
  else:
   sh(home);check('com.android.launcher3' in sh('dumpsys window displays | grep mCurrentFocus'),'launcher')
   cmd={'page':'input swipe 1500 1450 270 1450 310 && input swipe 270 1450 1500 1450 310','backhome':'input swipe 920 2930 920 1160 240','jelly':'input swipe 920 2930 920 1160 240','recents':'input keyevent KEYCODE_APP_SWITCH','switch':'input swipe 350 2920 1510 2920 260'}[scene]
  target='com.android.camera2' if cam else 'org.lineageos.jelly.dev' if scene=='switch' else 'com.android.launcher3'
  def prepare():
   if scene=='switch':
    sh('am start -W -n org.lineageos.jelly.dev/org.lineageos.jelly.MainActivity && am start -W -a android.settings.SETTINGS')
    check('com.android.settings' in sh('dumpsys window displays | grep mCurrentFocus'),'settings')
   if scene in ('backhome','jelly'):
    pkg='com.android.settings' if scene=='backhome' else 'org.lineageos.jelly.dev'
    sh('am start -W -a android.settings.SETTINGS' if scene=='backhome' else 'am start -W -n org.lineageos.jelly.dev/org.lineageos.jelly.MainActivity')
    check(pkg in sh('dumpsys window displays | grep mCurrentFocus'),'app focus')
  if not cam:
   prepare();sh(cmd);check(target in ready(),'warmup '+sh('dumpsys window displays | grep mCurrentFocus'))
   if scene=='recents':sh(home);ready()
  mode=display()
  check(any('vsyncRate=144.00 Hz' in s for s in mode),'mode')
  log(name+'.state',[snap(),groups(),mode,sh('settings get system screen_brightness; settings get global animator_duration_scale; settings get global window_animation_scale; settings get global transition_animation_scale')])
  proc=trace()
  for i in range(1,2 if cam else 4):
   prepare()
   log(name+'.group',[i,snap(),groups()])
   a,b=trial(i,cmd)
   xml=ready()
   check(target in xml,'wrong activity')
   if scene=='switch':check(target in sh('dumpsys window displays | grep mCurrentFocus'),'switch focus')
   log(name+'.jsonl',[scene,i,a,b,hashlib.sha256(xml.encode()).hexdigest()[:12]])
   print(i,a,b,flush=True)
   if scene=='recents' and i<3:sh(home);ready()
  last=time.monotonic()
  log(name+'.group',['end',snap(),groups()])
  idle(5-(float(sh('cat /proc/uptime').split()[0])-b))
  log(name+'.idle',[snap(),groups(),display()])
  for sec in [6,7,8]:
   idle(sec-(float(sh('cat /proc/uptime').split()[0])-b));log(name+'.curve',[snap()])
 finally:
  try:sh('input keyevent KEYCODE_BACK' if cam else home)
  finally:sh('input keyevent KEYCODE_SLEEP')
 check(proc.wait(timeout=32)==0,proc.stderr.read()[-300:])
 with open(name+'.b64','rb') as src,open(name+'.pftrace','xb') as out:base64.decode(src,out)
 logs(name)
run()
