from p0device import *
import xml.etree.ElementTree as ET
f='p0cam'+sys.argv[1]+'.jsonl'
check('deviceLocked=1' in sh('dumpsys trust') and 'Asleep' in sh('dumpsys power'),'device in use')
check(sh('wm user-rotation')=='free' and sh('settings get system user_rotation')=='0','rotation')
check(sh('getprop vendor.minigbm.debug')=='','UBWC')
def probe():
 xml=sh('uiautomator dump /proc/self/fd/1 | cat')
 tree=ET.fromstring(xml[:xml.index('</hierarchy>')+12])
 ui=[(n.get('resource-id'),n.get('content-desc'),n.get('bounds')) for n in tree.iter('node') if n.get('package')=='com.android.camera2']
 camera=[x.strip() for x in sh('dumpsys media.camera').splitlines() if re.search(r'Device [01] is|ACTIVE|Frames produced|frame count|Frame count|Stream [0-9]|[Ff]ormat:|[Uu]sage:|Output buffers|Camera ID:|[0-9]+ frames|CameraDeviceClient|[Dd]evice [0-9] dump',x)]
 log(f,[snap(),sh('dumpsys window displays | grep -E "mCurrentFocus|init="'),ui,camera,display()])
 print(ui[:16],camera[:14],flush=True)
 log(f+'.formats',[x.strip() for x in sh('dumpsys media.camera').splitlines() if re.search('format|size:|frames produced|stream [0-9]+:|usage:|stride|buffer count',x,re.I)][:35])
 return ui
log(f,[snap(),display()])
try:
 sh('input keyevent KEYCODE_WAKEUP')
 print(sh('am start -W -a android.media.action.STILL_IMAGE_CAMERA_SECURE'))
 ui=probe()
 if len(sys.argv)>2:
  for n in sys.argv[2:]:
   if n.startswith('r'):sh('wm user-rotation lock '+str(int(n[1:])))
   else:
    if n=='camera_toggle_button' and not any(k.endswith('/'+n) for k,d,b in ui):
     b,=[b for k,d,b in ui if k.endswith('/mode_options_toggle')]
     x,y,u,v=map(int,re.findall(r'\d+',b))
     sh(f'input tap {(x+u)//2} {(y+v)//2}')
     ui=probe()
    b,=[b for k,d,b in ui if k.endswith('/'+n)]
    x,y,u,v=map(int,re.findall(r'\d+',b))
    sh(f'input tap {(x+u)//2} {(y+v)//2}')
   ui=probe()
finally:
 try:
  if len(sys.argv)>2:sh('wm user-rotation lock 0 && wm user-rotation free')
  if 'com.android.camera2' in sh('dumpsys window displays | grep mCurrentFocus'):sh('input keyevent KEYCODE_BACK')
 finally:sh('input keyevent KEYCODE_SLEEP')
logs(f[:-6]);print(sh('wm user-rotation'),snap())
