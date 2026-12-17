from p0device import *
from concurrent.futures import ThreadPoolExecutor
from threading import Event
def checkhome():
 xml=sh('uiautomator dump /proc/self/fd/1 | cat')
 check('com.android.launcher3' in xml and 'apps_list_view' not in xml,'home')
def event(cmd):
 s=sh('cat /proc/uptime; '+cmd+'; cat /proc/uptime')
 a,b=[float(x.split()[0]) for x in s.splitlines() if re.fullmatch(r'[\d.]+ [\d.]+',x)]
 return a,b
def sample(k,c):
 script='set -eo pipefail; while read -t 2 x; do case $x in q) exit 0;; s) cat /proc/uptime /dev/cpuctl/top-app/cpu.uclamp.min /sys/devices/system/cpu/cpufreq/policy4/scaling_min_freq | tr "\\n" " ";echo;; *) exit 5;; esac;done;exit 4'
 with sp.Popen(adb+['shell','-T','su 0 sh -c '+shlex.quote(script)],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,text=True) as p,ThreadPoolExecutor(1) as pool:
  def send(x):p.stdin.write(x+'\n');p.stdin.flush()
  r=[];a=b=None
  try:
   act=pool.submit(event,c)
   while len(r)<190:
    send('s')
    l=p.stdout.readline().split()
    check(len(l)==4,l)
    r.append(list(map(float,[l[0],l[2],l[3]])))
    if act.done():
     a,b=act.result()
     if r[-1][0]>b+.85:break
    Event().wait(.012)
   check(b is not None and r[-1][0]>b+.8,'samples')
   log('r3votes.jsonl',[k,a,b,r])
   print(k,a,b,[(round(t-b,2),u,f) for i,(t,u,f) in enumerate(r) if not i or r[i-1][1:]!=r[i][1:]][:17],flush=True)
  finally:
   send('q');check(p.wait(timeout=2)==0,p.stderr.read())
def ts():
 dev='/dev/input/event3'
 def ev(t,c,v):return f'sendevent {dev} {t} {c} {v}'
 up=';'.join([ev(3,57,-1),ev(1,330,0),ev(0,0,0)])
 s='set -e; trap '+shlex.quote(up)+' EXIT; '+';'.join([ev(3,47,0),ev(3,57,1337),ev(3,53,15000),ev(3,54,15300),ev(3,48,6),ev(3,58,80),ev(1,330,1),ev(0,0,0)])
 for x in range(14600,2799,-400):s+=';'+ev(3,53,x)+';'+ev(0,0,0)
 return 'su 0 sh -c '+shlex.quote(s)
try:
 check('deviceLocked=0' in sh('dumpsys trust'),'locked')
 sh('input keyevent HOME');checkhome()
 cfg=base64.b64encode(Path('r3touch.pb').read_bytes()).decode()
 with open('r3pulse.b64','xb') as out:
  p=sp.Popen(adb+['shell','-T','set -o pipefail; echo '+cfg+' | base64 -d | perfetto -c - --notify-fd 2 -o - | base64'],stdout=out,stderr=sp.PIPE)
  while True:
   c=p.stderr.read(1)
   if c==b'\0':break
   if not c:raise ValueError('trace')
  sample('evdev',ts());checkhome()
  sample('dispatch','input touchscreen swipe 320 1450 1500 1450 460');checkhome()
  sh('input keyevent HOME');checkhome()
  sample('open','input touchscreen swipe 920 2220 920 560 270')
  check('apps_list_view' in sh('uiautomator dump /proc/self/fd/1 | cat'),'drawer')
  sample('close','input touchscreen swipe 920 640 920 2360 210');checkhome()
  sh('am start -W -a android.settings.SETTINGS')
  sample('return','input touchscreen swipe 920 2930 920 1160 240');checkhome()
  log('r3pulse.idle',[snap(),display()])
finally:sh('input keyevent KEYCODE_SLEEP')
check(p.wait(timeout=25)==0,p.stderr.read())
with open('r3pulse.b64','rb') as src,open('r3pulse.pftrace','xb') as dst:base64.decode(src,dst)
