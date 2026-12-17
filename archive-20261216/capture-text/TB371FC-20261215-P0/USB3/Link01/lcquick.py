import wireless_events as w, shlex, datetime, time,json
from pathlib import Path
base=Path("Antutu01")
prev=json.loads((base/"live.jsonl").read_text().splitlines()[-1])
dv=w.devices()
pair=w.endpoints(w.call('mdns','services'))
target=w.SERIAL if w.SERIAL in dv else next((k for k in dv if pair and (k==pair[1] or k.split('.')[0]==pair[0])),None)
if not target:
 print("No live transport, paired mDNS",bool(pair))
 raise SystemExit
known=w.identity(target)
print('verified',target==w.SERIAL,'wired',bool(pair),'advertised')
def read(cmd):
 return w.call('-s',target,'shell','-T','su 0 sh -c '+shlex.quote(cmd),timeout=10)
assert target==w.SERIAL
import subprocess as sp,re,xml.etree.ElementTree as ET
def sh(cmd,t=9):return w.call('-s',target,'shell','-T',cmd,timeout=t)
def focus():
 return sh("""dumpsys window | awk '/mCurrentFocus/{if(/launcher3/)print "launcher";else if(/com.android.settings/)print "settings";else print "other";exit}'""")
def findicon():
 assert focus()=='launcher'
 raw=w.call('-s',target,'exec-out','uiautomator','dump','/dev/tty',timeout=12)
 tree=ET.fromstring(raw[raw.index('<?xml'):raw.index('</hierarchy>')+12])
 return [e.get('bounds') for e in tree.iter('node') if e.get('package')=='com.android.launcher3' and e.get('clickable')=='true' and (e.get('text') in ['\u8bbe\u7f6e','Settings'] or e.get('content-desc') in ['\u8bbe\u7f6e','Settings'])]
import base64
folder=Path('../../Launch01')
folder.mkdir(exist_ok=True)
cfg="""buffers { size_kb: 49152 fill_policy: RING_BUFFER }
duration_ms: 14000
data_sources { config { name: "android.surfaceflinger.frametimeline" } }
data_sources { config { name: "android.surfaceflinger.layers" surfaceflinger_layers_config { mode: MODE_ACTIVE } } }
data_sources { config { name: "linux.ftrace" ftrace_config { ftrace_events: "sched/sched_switch" ftrace_events: "sched/sched_waking" ftrace_events: "power/cpu_frequency" ftrace_events: "drm/drm_vblank_event" atrace_categories: "gfx" atrace_categories: "input" atrace_categories: "am" atrace_categories: "view" atrace_categories: "wm" atrace_apps: "com.android.launcher3" atrace_apps: "com.android.settings" } } }
"""
def waitapp(app):
 deadline=time.monotonic()+4
 while time.monotonic()<deadline:
  if focus()==app:return
 raise RuntimeError("focus timeout "+app)
def mark(cmd):
 print(sh("cat /proc/uptime; "+cmd+";cat /proc/uptime"),flush=True)
icons=findicon()
print(icons,flush=True)
assert len(icons)==1
cmd='set -o pipefail;echo '+base64.b64encode(cfg.encode()).decode()+'|base64 -d|perfetto --txt -c - --notify-fd 2 -o - | base64'
with open(folder/'start.b64','xb') as fp:
 proc=sp.Popen([w.ADB,'-s',target,'shell','-T',cmd],stdout=fp,stderr=sp.PIPE)
 b=bytearray()
 while len(b)<4096:
  v=proc.stderr.read(1)
  if v==b'\0':break
  if not v:raise RuntimeError(b[-420:])
  b+=v
 for i in range(3):
  if not icons:break
  x,y,x2,y2=map(int,re.findall(r'\d+',icons[0]))
  assert focus()=='launcher'
  mark("input tap %d %d"%((x+x2)//2,(y+y2)//2))
  waitapp("settings")
  sh('dumpsys activity activities | grep -m1 mResumedActivity | wc -l')
  assert focus()=='settings'
  mark('input keyevent KEYCODE_HOME')
  waitapp("launcher")
  if i!=2:
   icons=findicon()
   if not icons:
    assert focus()=='launcher'
    sh('input swipe 900 2310 900 570 310')
    icons=findicon()
   print(icons,flush=True)
 print('returned',focus(),flush=True)
 proc.wait(timeout=24)
 assert proc.returncode==0,proc.stderr.read()[-210:]
(folder/'start.pftrace').write_bytes(base64.b64decode((folder/'start.b64').read_bytes()))
print('complete')
