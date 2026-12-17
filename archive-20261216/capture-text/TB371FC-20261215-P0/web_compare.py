import json,sys,base64,time,hashlib,subprocess as sp, re, shlex,threading,html
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from xml.etree import ElementTree as ET
device=['D:/TB371FC/platform-tools/adb.exe','-s','TB371FC-UNIT-A']
port=38087
url=f'http://127.0.0.1:{port}/test'
class Page(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_GET(self):
  if self.path!='/test':self.send_error(404);return
  content=('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>TB371FC rendering</title><style>body{font-family:sans-serif;margin:0;color:#23354a}article{padding:14px;margin:8px;border-radius:12px;background:#edf2f6}b{color:#234588}p{line-height:1.6}</style>'+''.join(f'<article><b>TB37 card {i:03}</b><p>Android display and rendering. A fixed article list for measuring scroll, text and surface presentation across browsers.</p></article>' for i in range(72))).encode()
  self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(content)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(content)
  self.server.ready.set()
def sh(cmd):
 return sp.check_output(device+['shell',cmd],timeout=20).decode('utf8','replace').replace('\r','').strip()
def pipeline(pkg):
 s=sh('dumpsys gfxinfo '+pkg)
 return [x.strip() for x in s.splitlines() if 'Pipeline=' in x]
def evidence(pkg):
 report=sh('dumpsys SurfaceFlinger')
 visible=report.split('Display 0 HWC layers (top to bottom):')[-1].split('Composition') [0]
 matches=[line.strip()[:100] for line in visible.splitlines() if re.search(r'\|\s*(DEVICE|CLIENT)\s*\|',line)]
 mem=sh('dumpsys meminfo '+pkg)
 m=re.search(r'TOTAL PSS:\s+(\d+)',mem)
 return dict(app=pkg,pipeline=pipeline(pkg),pss=int(m[1]) if m else None,mode=re.search(r'activeMode=.*?vsyncRate=(\S+)',report)[1],layers=matches[:6],battery=sh('cat /sys/class/power_supply/mm8013/{temp,voltage_now,current_now}').splitlines(),gpu=sh('cat /sys/class/devfreq/3d00000.gpu/cur_freq'))
def visible_state(pkg):
 if pkg not in sh('dumpsys window displays | grep mCurrentFocus'):raise RuntimeError('wrong focus')
 x=sh('uiautomator dump /proc/self/fd/1 | cat').split('UI hierchary dumped')[0].strip()
 if not x.startswith('<?xml'):raise RuntimeError('no view info')
 root=ET.fromstring(x)
 return [t for t in re.findall('TB37 card ([0-9]+)',x)][:3],len(root.findall(".//node[@class='android.webkit.WebView']"))
def launch(pkg,mode,server):
 if mode not in ('skiagl','skiavk') or sh('getprop debug.hwui.renderer'):raise RuntimeError('unsafe override state')
 if 'deviceLocked=0' not in sh('dumpsys trust'):raise RuntimeError('locked')
 server.ready.clear()
 try:
  sh('su 0 setprop debug.hwui.renderer '+mode)
  if sh('getprop debug.hwui.renderer')!=mode:raise RuntimeError('property mismatch')
  startup=sh('am start -W -S -a android.intent.action.VIEW -p '+pkg+' -d '+url)
  if 'Status: ok' not in startup:raise RuntimeError('browser launch')
 finally:
  sh("su 0 setprop debug.hwui.renderer ''")
 if sh('getprop debug.hwui.renderer'):raise RuntimeError('debug prop retained')
 if not server.ready.wait(6):raise RuntimeError('browser did not load test page')
 print('loaded',pkg,pipeline(pkg),visible_state(pkg),flush=True)
 expected={'skiagl':'OpenGL','skiavk':'Vulkan'}[mode]
 if not any(expected in r for r in pipeline(pkg)):raise RuntimeError('unexpected pipeline')
def run(pkg,mode,tag,server):
 launch(pkg,mode,server)
 steps=['input swipe 1160 2240 1160 810 400','input swipe 1160 810 1160 2240 400']
 sh(' && '.join(steps))
 state=evidence(pkg)
 print('pre',state['mode'],state['layers'][:2],flush=True)
 data=Path('light.pb').read_bytes()
 cmd='set -o pipefail; echo '+base64.b64encode(data).decode()+' | base64 -d | perfetto -c - --notify-fd 2 -o - | base64'
 with open(tag+'.b64','xb') as out:
  p=sp.Popen(device+['shell','-T',cmd],stdout=out,stderr=sp.PIPE)
  log=bytearray()
  while len(log)<4096:
   c=p.stderr.read(1)
   if c==b'\0':break
   if not c:raise RuntimeError(log[-350:])
   log.extend(c)
  else:raise RuntimeError('trace init')
  try:
   for i in range(6):
    result=sh('cat /proc/uptime && '+steps[i%2]+' && cat /proc/uptime')
    ts=[float(x.split()[0]) for x in result.splitlines()]
    mark=visible_state(pkg)
    print(i,mark,flush=True)
    with open(tag+'.jsonl','a') as f:f.write(json.dumps(['web',i+1,*ts,mark])+'\n')
   Path(tag+'.state').write_text(json.dumps([state,evidence(pkg)]))
  finally:
   code=p.wait(timeout=50)
   if code:raise RuntimeError(p.stderr.read()[-300:])
 with open(tag+'.b64','rb') as src,open(tag+'.pftrace','xb') as dst:base64.decode(src,dst)
if __name__=='__main__':
 pkg,mode,tag=sys.argv[1:]
 if pkg not in ('org.lineageos.jelly.dev','mark.via'):raise ValueError(pkg)
 with ThreadingHTTPServer(('127.0.0.1',port),Page) as server:
  server.ready=threading.Event()
  threading.Thread(target=server.serve_forever,daemon=True).start()
  sp.run(device+['reverse','--no-rebind','tcp:'+str(port),'tcp:'+str(port)],check=True)
  try:run(pkg,mode,tag,server)
  finally:
   sp.run(device+['reverse','--remove','tcp:'+str(port)],check=True)
   server.shutdown()
   sh('input keyevent KEYCODE_HOME')
