from gate2 import battery,root,run
import re,sys,collections,csv
battery('device')
out=root/sys.argv[1]
rows=list(csv.DictReader((out/'metrics.csv').open()))
start=float(rows[0]['uptime'])
end=float(rows[-1]['uptime'])
print(start,end,"duration",end-start)
k=run("shell","dmesg",timeout=35)
parsed=[(float(m[1]),m[2]) for x in k.splitlines() if (m:=re.match(r'^\[\s*([\d.]+)\]\s*(.*)',x))]
print('coverage',parsed[0][0],parsed[-1][0])
if parsed[0][0]>start or parsed[-1][0]<end: sys.exit("Window incomplete")
events=[(t,line) for t,line in parsed if start<=t<=end]
health=[(t,line) for t,line in events if re.search(r"healthd: battery|hal_health_default|mm8013|usb disconnect|smb1396|charging|thermal|pm8150b",line,re.I)]
(out/'health-events.txt').write_text('\n'.join(f"{t} {line}" for t,line in health)+'\n', encoding='utf-8')
counts=collections.Counter(m[1] for t,line in events if (m:=re.search(r"init: Service '([^']+)' .*exited with status [1-9]",line)))
(out/'exits.txt').write_text('\n'.join(f"{n} {name}" for name,n in counts.most_common())+'\n',encoding='utf8')
print('nonzero service exits',len(counts),sum(counts.values()))
print('relevant events',len(health))
for item in health[:8]:print(item)
for name,cmd in [('state',"""getprop init.svc.tb371fc_qseecomd;getprop init.svc.vendor.fps_hal;getprop init.svc.health-hal-2-1;cat /sys/class/power_supply/mm8013/uevent;cat /sys/class/typec/port0/{power_role,power_operation_mode};dumpsys battery;dumpsys activity service com.android.systemui/.SystemUIService BatteryController |grep -E 'mLevel=|mCharging='"""),('restart',"""getprop |grep -E 'init.svc.*restarting'""")]:
    battery('device')
    (out/(name+'.txt')).open('x',encoding='utf-8').write(run('shell',cmd)+'\n')
