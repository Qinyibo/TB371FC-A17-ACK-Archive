import subprocess as sp,sys,hashlib,shlex,re,base64
from pathlib import Path
adb=['D:/TB371FC/platform-tools/adb.exe','-s','TB371FC-UNIT-A']
def root(cmd):
 return sp.check_output(adb+['shell','-T','su 0 sh -c '+shlex.quote('set -eu; '+cmd)],text=True,timeout=16).strip()
name=sys.argv[1]
assert 'deviceLocked=0' in root('dumpsys trust | grep -o deviceLocked=. | head -1')
assert 'cur=1840x2944' in root('dumpsys window displays | grep init=')
tmp=root('mktemp -d /dev/p1venus.XXXXXXXX')
assert re.fullmatch(r'/dev/p1venus\.[a-zA-Z0-9]{8}',tmp)
print(tmp,flush=True)
root('chown shell:shell '+tmp)
files=[Path('screen.jar'),Path('../P1V03/hdr.mp4')]
try:
 for p in files:
  sp.run(adb+['push',str(p),tmp+'/'],check=True,timeout=30)
  assert root('sha256sum '+tmp+'/'+p.name).split()[0]==hashlib.sha256(p.read_bytes()).hexdigest()
 root('chmod 0444 '+tmp+'/screen.jar')
 cfg=b"""buffers { size_kb: 32768 fill_policy: DISCARD }
duration_ms: 38000
data_sources { config { name: "android.surfaceflinger.frametimeline" } }
data_sources { config { name: "linux.ftrace" ftrace_config {ftrace_events: "drm/drm_vblank_event" atrace_categories: "gfx"} } }
"""
 with open(name+'.b64','xb') as stream:
  p=sp.Popen(adb+['shell','-T','set -o pipefail; echo '+base64.b64encode(cfg).decode()+' | base64 -d | perfetto --txt -c - --notify-fd 2 -o - | base64'],stdout=stream,stderr=sp.PIPE)
  log=bytearray()
  while len(log)<5000:
   c=p.stderr.read(1)
   if c==b'\0':break
   if not c:raise RuntimeError(log[-400:])
   log+=c
  else:raise RuntimeError('trace setup')
  print('trace ready',flush=True)
  cmd=f'cd {tmp} && CLASSPATH={tmp}/screen.jar app_process /system/bin ScreenDecode hdr.mp4 30 30 30'
  with open(name+'.log','xb') as f:
   r=sp.run(adb+['shell','-T','su 0 sh -c '+shlex.quote(cmd)],stdout=f,stderr=sp.STDOUT,timeout=85)
  print(Path(name+'.log').read_text()[-700:],flush=True)
  root('input keyevent KEYCODE_SLEEP')
  if p.wait(timeout=76):raise RuntimeError(p.stderr.read()[-500:])
 with open(name+'.b64','rb') as src,open(name+'.pftrace','xb') as dst:base64.decode(src,dst)
 r.check_returncode()
finally:
 root('input keyevent KEYCODE_SLEEP')
 root('cd '+tmp+' && rm screen.jar hdr.mp4 && rmdir '+tmp)
