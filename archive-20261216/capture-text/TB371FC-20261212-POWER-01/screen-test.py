from gate2 import battery,run,root
from threading import Event
import time
def screen(key):
    battery('device',True)
    print(run('shell','cat /proc/uptime; input keyevent KEYCODE_'+key))
def sample():
    battery('device')
    data=run('shell',"""cat /sys/class/backlight/panel0-backlight/brightness /sys/class/power_supply/mm8013/status
dumpsys battery | grep -E '^  (level:|status:|voltage:)'
dumpsys activity service com.android.systemui/.SystemUIService BatteryController |grep -E 'mLevel=|mCharging='""")
    print(data)
if run('shell','cat /sys/class/backlight/panel0-backlight/brightness')!='0':
    raise SystemExit('expected screen off')
screen('WAKEUP')
for i in range(16):
    sample()
    Event().wait(4)
    if i==6:
        screen('SLEEP')
