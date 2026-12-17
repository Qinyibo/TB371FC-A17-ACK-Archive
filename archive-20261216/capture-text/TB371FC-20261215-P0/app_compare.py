import json,sys,base64,time,hashlib,subprocess as sp, re
from pathlib import Path
from xml.etree import ElementTree as ET
device=['D:/TB371FC/platform-tools/adb.exe','-s','TB371FC-UNIT-A']
url='https://www.w3.org/TR/CSS2/intro.html'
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
 visible=[(e.get('bounds'),e.get('text')) for e in root.iter() if e.get('text') and e.get('bounds')]
 if 'net::ERR' in x:raise RuntimeError('WebView network error')
 if pkg.startswith('org.lineageos') and ('WebView' not in x or 'Introduction to CSS' not in x):raise RuntimeError('missing CSS article')
 if len(visible)<4:raise RuntimeError('insufficient content')
 return hashlib.sha256(repr(visible).encode()).hexdigest()[:12],len(visible)
def launch(pkg,mode):
 if sh('getprop debug.hwui.renderer'):raise RuntimeError('override still set')
 if 'deviceLocked=0' not in sh('dumpsys trust'):raise RuntimeError('locked')
 print('loaded',pkg,pipeline(pkg),visible_state(pkg),flush=True)
 expected={'skiagl':'OpenGL','skiavk':'Vulkan'}[mode]
 if not any(expected in r for r in pipeline(pkg)):raise RuntimeError('unexpected pipeline')
def run(pkg,mode,tag):
 launch(pkg,mode)
 steps=['input swipe 1160 2240 1160 810 400','input swipe 1160 810 1160 2240 400']
 sh(' && '.join(steps))
 state=evidence(pkg)
 print('pre',state['mode'],state['layers'][:2],flush=True)
 data=Path('frameonly.pb').read_bytes()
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
 if pkg not in ('org.lineageos.jelly.dev','com.heytap.market'):raise ValueError(pkg)
 try:run(pkg,mode,tag)
 finally:sh('input keyevent KEYCODE_HOME')
