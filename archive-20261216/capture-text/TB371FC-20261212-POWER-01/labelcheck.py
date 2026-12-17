from gate2 import battery,run,root
import re
battery('device')
kmsg=run('shell',"""dmesg |grep -E 'healthd|hal_health_default|power_supply|mm8013|charger|pm8150b|smb1396|thermal'""",timeout=18)
lines=[]
for x in kmsg.splitlines():
    t=re.match(r'\[\s*(\d+\.\d+)',x)
    if t and float(t[1])>1333.10:
        lines.append(x)
(root/'health-verified.txt').write_text('\n'.join(lines),encoding='utf-8')
print('events',len(lines))
for x in lines:
    if 'healthd: battery' in x or 'hal_health_default' in x:
        print(x[:230])
print(run('shell',"""cat /proc/uptime;ls -Z /sys/class/power_supply/mm8013/present;getprop init.svc.health-hal-2-1;dumpsys activity service com.android.systemui/.SystemUIService BatteryController | grep -E 'mLevel=|mCharging='"""))
