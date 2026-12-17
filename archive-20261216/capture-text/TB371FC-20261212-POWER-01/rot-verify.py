from gate2 import run,root,battery
import re
d=root/'music02'/'rotread'
def sh(s,timeout=10):return run('shell',s,timeout=timeout)
def current():
    return int(sh('dumpsys display |grep "mCurrentOrientation=" |head -n 1').split('=')[1])
def state():
    return sh('wm user-rotation; settings get system accelerometer_rotation; settings get system user_rotation').splitlines()
def power():
    return sh('dumpsys power |grep -F "mWakefulness=" |head -n 1').split('=')[1]
battery('device')
assert sh('getprop ro.audio.monitorRotation')=='true'
old=state()
print("before",old,current(),power())
assert old[0]=='free' and old[1]=='1' and old[2] in '0123'
expected=['RRLL','LRLR','LLRR','RLRL']
pid=int(sh('pidof android.hardware.audio.service-aidl.tb371fc'))
asleep=power()=='Asleep'
with (d/'rotate-log.txt').open('x') as f:
    try:
        if asleep:sh('input keyevent KEYCODE_WAKEUP')
        at=current()
        for i in range(1,5):
            x=(at+i)%4
            t=sh('date "+%m-%d %H:%M:%S.%3N"')
            sh('wm user-rotation lock '+str(x))
            s=sh(f'logcat --pid={pid} -v monotonic -T "{t}" -e "TB371FC speaker rotation DEG_{90*x} slots {expected[x]}" -m 1',7)
            print(s,flush=True)
            print(s,file=f,flush=True)
            print("orientation",current())
            assert current()==x
    finally:
        sh('wm user-rotation lock '+old[2])
        sh('wm user-rotation free')
        if asleep:sh('input keyevent KEYCODE_SLEEP')
        print('restored',state(),power())
        assert old==state()

