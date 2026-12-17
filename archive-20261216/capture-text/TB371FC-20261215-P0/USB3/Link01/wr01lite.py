import wireless_events as w, shlex, datetime, time,json
from pathlib import Path
base=Path("Antutu01")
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
def overview():
 return sh(guard)=='yes' and sh("dumpsys SurfaceFlinger --list |grep -c 'Overview Blur'")!='0'
assert overview()
cfg="""buffers { size_kb: 49152 fill_policy: RING_BUFFER }
duration_ms: 6000
data_sources { config { name: "android.surfaceflinger.frametimeline" } }
data_sources { config { name: "linux.process_stats" process_stats_config {scan_all_processes_on_start: true } } }
data_sources {config {name:"linux.ftrace" ftrace_config {ftrace_events:"drm/drm_vblank_event" ftrace_events:"dma_fence/dma_fence_init" ftrace_events:"dma_fence/dma_fence_signaled" ftrace_events:"binder/binder_transaction" ftrace_events:"binder/binder_transaction_received" ftrace_events:"dpu/dpu_enc_trigger_flush" ftrace_events:"dpu/dpu_crtc_complete_commit" ftrace_events:"drm_msm_atomic/msm_atomic_commit_tail_start" ftrace_events:"drm_msm_atomic/msm_atomic_commit_tail_finish" atrace_categories:"gfx" atrace_categories:"hal" } } }
"""
cmd='set -o pipefail;echo '+base64.b64encode(cfg.encode()).decode()+'|base64 -d|perfetto --txt -c - --notify-fd 2 -o - | base64'
with open(folder/'wr01lite.b64','xb') as fp:
 proc=sp.Popen([w.ADB,'-s',target,'shell','-T',cmd],stdout=fp,stderr=sp.PIPE)
 b=bytearray()
 while len(b)<4096:
  v=proc.stderr.read(1)
  if v==b'\0':break
  if not v:raise RuntimeError(b[-420:])
  b+=v
 assert v==b'\0'
 for i in range(3):
  if not overview():break
  print(sh('cat /proc/uptime;input swipe 1390 1450 470 1450 420 && input swipe 470 1450 1390 1450 420;cat /proc/uptime'))
 print("swipes finished",flush=True)
 proc.wait(timeout=17)
 assert proc.returncode==0,proc.stderr.read()[-240:]
(folder/'wr01lite.pftrace').write_bytes(base64.b64decode((folder/'wr01lite.b64').read_bytes()))
print('complete')
