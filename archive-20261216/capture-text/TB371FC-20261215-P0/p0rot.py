from p0device import *
from PIL import Image,ImageStat
import io
check(sh('wm user-rotation')=='free' and sh('settings get system user_rotation')=='0' and 'deviceLocked=0' in sh('dumpsys trust'),'not ready')
try:
 sh('input keyevent KEYCODE_HOME')
 for j,r in enumerate((0,1,3,0)):
  sh('wm user-rotation lock '+str(r))
  check('com.android.launcher3' in sh('uiautomator dump /proc/self/fd/1 | cat'),'launcher')
  w,h=(2944,1840) if r else (1840,2944)
  cmd=f'input swipe {w*4//5} {h//2} {w//5} {h//2} 310 && input swipe {w//5} {h//2} {w*4//5} {h//2} 310'
  state=sh('dumpsys window displays | grep -E "init=|mCurrentFocus"')
  check(f'cur={w}x{h}' in state,state)
  sh(cmd)
  check('com.android.launcher3' in sh('uiautomator dump /proc/self/fd/1 | cat'),'launcher after')
  im=Image.open(io.BytesIO(sp.check_output(adb+['exec-out','screencap','-p'])))
  check(im.size==(w,h),im.size)
  stat=[(s.mean[:3],s.stddev[:3]) for s in [ImageStat.Stat(im.crop((k*w//8,0,(k+1)*w//8,h))) for k in range(8)]]
  columns=[hashlib.sha256(im.crop((x,0,x+1,h)).tobytes()).digest() for x in range(w)]
  meta=[r,state,stat,len(set(columns)),hashlib.sha256(im.tobytes()).hexdigest(),display(),snap()]
  log('p0rot.jsonl',meta)
  print(r,len(set(columns)),[round(s[1][1]) for s in stat],flush=True)
finally:
 try:sh('wm user-rotation lock 0 && wm user-rotation free')
 finally:sh('input keyevent KEYCODE_SLEEP')
logs('p0rot')
