import subprocess as sp,re,collections as co
def a(cmd):
 r=sp.run(['D:/TB371FC/platform-tools/adb.exe','-s','TB371FC-UNIT-A','shell',cmd],capture_output=True,timeout=18)
 if r.returncode: print('rc',r.returncode,r.stderr.decode(errors='replace')[:180])
 if r.returncode: r.check_returncode()
 return r.stdout.decode('utf8','replace').strip()
import json,time
from pathlib import Path
def take():
 s=a('dumpsys SurfaceFlinger').replace('\r','')
 g=lambda k:int(re.search(k+r': (\d+)',s)[1])
 px=list(map(int,re.search(r'TOTAL: (\d+) / GPU: (\d+)',s).groups()))
 layers=re.findall(r'\|\s*(CLIENT|DEVICE)\s*\|\s*(\S+)\s*\|',s)
 return [g('Total frames count'),g('Failed to test commit frames'),g('Failed to commit frames'),g('GPU missed frame count'),*px],dict(co.Counter(' '.join(l) for l in layers)),re.search(r'activeMode=.*?vsyncRate=(\S+)',s)[1]
import sys
original=a('wm user-rotation')
assert original=='free' and a('settings get system user_rotation')=='0'
print(a('input keyevent KEYCODE_WAKEUP; getprop vendor.hwc.drm.scale_with_gpu; getprop init.svc_debug_pid.vendor.hwcomposer-3'))
try:
 for rotation in (1,0):
  a('wm user-rotation lock '+str(rotation))
  ui=a('uiautomator dump /proc/self/fd/1 | cat')
  assert 'com.android.systemui' in ui
  w,h=(1840,2944) if rotation==0 else (2944,1840)
  cmd=f'input swipe {w//2} 4 {w//2} {h//2} 300 && input swipe {w//2} {h*3//4} {w//2} 1 335'
  a(cmd)
  x,b,hz=take()
  a(' && '.join([cmd]*3))
  y,c,hz2=take()
  result=dict(rotation=rotation,active=a('dumpsys window displays | grep -m 1 init=')[:100],hz=[hz,hz2],delta=[i-j for i,j in zip(y,x)],layers=[b,c])
  print(result,flush=True)
  with Path(sys.argv[1]+'.jsonl').open('a') as f:f.write(json.dumps(result)+'\n')
finally:
 print(a('wm user-rotation lock 0 && wm user-rotation free && input keyevent KEYCODE_SLEEP && wm user-rotation'))
