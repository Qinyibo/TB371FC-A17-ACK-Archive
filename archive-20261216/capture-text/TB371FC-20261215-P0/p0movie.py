from p0device import *
from PIL import Image
import io
check('volume is 0 in' in sh('cmd media_session volume --stream 3 --get'),'audio')
check(sh('wm user-rotation')=='free' and sh('settings get system user_rotation')=='0' and 'deviceLocked=0' in sh('dumpsys trust'),'not ready')
log('p0movie.start',[snap(),display()])
try:
 print(sh('am start -S -W -a android.intent.action.VIEW -n com.android.gallery3d/.app.MovieActivity -d content://media/external/video/media/52 -t video/mp4'))
 for r in (0,1,0):
  sh('wm user-rotation lock '+str(r))
  ui=sh('uiautomator dump /proc/self/fd/1 | cat')
  check('com.android.gallery3d' in ui,'wrong ui')
  focus=sh('dumpsys window displays | grep -E "init=|mCurrentFocus"')
  check('MovieActivity' in focus,focus)
  codec=[x.strip() for x in sh('dumpsys media.resource_manager; logcat -d -v monotonic -s MediaCodec CCodec').splitlines() if re.search('venus|avc|frames rendered|frames decoded|output buffers|frame rate|frames dropped|frame count|color-format|1920|1080',x,re.I)]
  codec.extend([l for l in root('cat /sys/class/video4linux/video0/name; ls -l /proc/$(pidof android.hardware.media.c2-default-service)/fd').splitlines() if 'video' in l or 'venus' in l])
  print([l for l in codec if 'video0' in l],re.findall('text="([^"]+)"',ui)[:4],flush=True)
  media=[x.strip() for x in sh('dumpsys media.player').splitlines() if re.search('venus|avc|decoded|rendered|dropped|frame|video|position',x,re.I)]
  sf=display()
  surf=[x for x in sh('dumpsys SurfaceFlinger --list').splitlines() if 'MovieActivity' in x]
  im=Image.open(io.BytesIO(sp.check_output(adb+['exec-out','screencap','-p'])))
  w,h=im.size
  vh=round(w*9/16)
  pixels=list(im.crop((0,(h-vh)//2,w,(h+vh)//2)).convert('L').resize((48,27)).getdata())
  log('p0movie.jsonl',[r,snap(),focus,codec,media,sf,surf,[w,h],pixels])
  print(r,w,h,[x for x in codec+media if 'venus' in x.lower() or 'frames' in x.lower()][:5],flush=True)
finally:
 try:sh('input keyevent KEYCODE_BACK && wm user-rotation lock 0 && wm user-rotation free && input keyevent KEYCODE_HOME')
 finally:sh('input keyevent KEYCODE_SLEEP')
logs('p0movie')
log('p0movie.end',[snap(),sh('wm user-rotation; settings get system user_rotation; cmd media_session volume --stream 3 --get')])
