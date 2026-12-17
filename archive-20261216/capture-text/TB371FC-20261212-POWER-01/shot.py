from gate2 import battery,run,root
import time
from threading import Event
def perform(cmd):
    battery('device',True)
    print(run('shell',cmd),flush=True)
q='content query --uri content://media/external/images/media --projection _id:_display_name:relative_path:_size:is_pending:width:height --where "relative_path=\'Pictures/Screenshots/\'"'
battery('device',True)
before=run('shell',q)
perform('input keyevent KEYCODE_WAKEUP')
perform('am start -W -a android.settings.BATTERY_SAVER_SETTINGS')
focus=run('shell','dumpsys window | grep mCurrentFocus |head -1')
print(focus)
if 'com.android.settings' not in focus:sys_exit='Unexpected focus'; raise SystemExit(sys_exit)
perform('input keyevent KEYCODE_SYSRQ')
deadline=time.monotonic()+12
while time.monotonic()<deadline:
    battery('device')
    after=run('shell',q)
    new=[x for x in after.splitlines() if '_id=' in x and x.split('_id=')[1].split(',')[0] not in [b.split('_id=')[1].split(',')[0] for b in before.splitlines() if '_id=' in b] and 'is_pending=0' in x and 'Screenshot_' in x and '_size=0,' not in x]
    if len(new)==1:
        print(new[0],flush=True)
        name=new[0].split('_display_name=')[1].split(',')[0]
        import re
        if not re.fullmatch(r'Screenshot_[a-zA-Z_0-9.\-]+.png',name):raise ValueError(name)
        print(run('shell','sha256sum /sdcard/Pictures/Screenshots/'+name))
        break
    Event().wait(.6)
else: raise SystemExit('no completed screenshot in MediaStore')
perform('input keyevent KEYCODE_BACK')
perform('input keyevent KEYCODE_SLEEP')
