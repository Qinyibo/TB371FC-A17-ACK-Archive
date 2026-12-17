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
import base64
folder=Path('../../Frames-SF01')
assert 'cur=1840x2944' in sh('dumpsys window displays')
assert sh('pidof surfaceflinger')=='586'
guard="""dumpsys window | awk '/mCurrentFocus/{if(/launcher3|Recents|recents|Overview/)print "yes";exit}'"""
assert sh(guard)=='yes'
cfg="""buffers { size_kb: 49152 fill_policy: RING_BUFFER }
duration_ms: 5700
data_sources { config { name: "android.surfaceflinger.frametimeline" } }
data_sources { config { name: "linux.process_stats" process_stats_config {scan_all_processes_on_start: true } } }
data_sources { config { name: "linux.perf" perf_event_config {timebase {frequency: 999 } callstack_sampling {scope {target_pid: 586 } kernel_frames: false } } } }
data_sources {config {name:"linux.ftrace" ftrace_config {ftrace_events:"sched/sched_switch" ftrace_events:"sched/sched_waking" ftrace_events:"power/cpu_frequency" ftrace_events:"drm/drm_vblank_event" ftrace_events:"dma_fence/dma_fence_signaled" ftrace_events:"binder/binder_transaction" atrace_categories:"gfx" atrace_categories:"view" atrace_categories:"hal" atrace_categories:"input" atrace_apps:"com.android.launcher3" } } }
"""
cmd='set -o pipefail;echo '+base64.b64encode(cfg.encode()).decode()+'|base64 -d|perfetto --txt -c - --notify-fd 2 -o - | base64'
with open(folder/'wr01s.b64','xb') as fp:
 proc=sp.Popen([w.ADB,'-s',target,'shell','-T',cmd],stdout=fp,stderr=sp.PIPE)
 b=bytearray()
 while len(b)<4096:
  v=proc.stderr.read(1)
  if v==b'\0':break
  if not v:raise RuntimeError(b[-420:])
  b+=v
 assert v==b'\0'
 for i in range(3):
  if sh(guard)!='yes':break
  print(sh('cat /proc/uptime;input swipe 1390 1450 470 1450 420 && input swipe 470 1450 1390 1450 420;cat /proc/uptime'))
 print("swipes finished",flush=True)
 proc.wait(timeout=17)
 assert proc.returncode==0,proc.stderr.read()[-240:]
(folder/'wr01s.pftrace').write_bytes(base64.b64decode((folder/'wr01s.b64').read_bytes()))
print('complete')
