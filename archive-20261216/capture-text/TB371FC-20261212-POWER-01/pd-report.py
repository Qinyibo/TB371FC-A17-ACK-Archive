from gate2 import root,run,battery
import csv,statistics,json
d=root/'pd2'/'sample01'
data=list(csv.DictReader((d/'readings.csv').open()))
start=float(data[0]['uptime'])
end=float(data[-1]['uptime'])
if end-start<300:raise SystemExit('short window')
battery('device')
out=run('shell',"""dmesg | grep -E "healthd: battery|pmic-typec|pdphy|tcpm|mm8013|health@2.1|sysfs_batteryinfo|USB_STATE|usb disconnect" """,timeout=15)
(d/'window.log').open('x').write(out+'\n')
info=run('shell',"""cat /proc/uptime;cat /sys/class/power_supply/*/uevent;getprop init.svc.vendor.fps_hal;getprop init.svc.tb371fc_qseecomd;dumpsys battery; dumpsys activity service com.android.systemui/.SystemUIService |grep -iE 'mLevel=|mCharging=' |head -6""",timeout=18)
(d/'end.txt').open('x').write(info+'\n')
for col in ['soc','uv','ua','uah','temp','vbus','cc','hard','rx','android_soc']:
    v=[int(i[col]) for i in data]
    print(col,v[0],v[-1],min(v),max(v),round(statistics.mean(v),2))
print('n',len(data),'seconds',end-start,'max gap',max(float(b['uptime'])-float(a['uptime']) for a,b in zip(data,data[1:])))
print('all charging',sum(v['status']=='Charging' and int(v['ua'])<0 and v['android_status']=='2' and v['online']=='1' for v in data))
print('soc lags',[(v['uptime'],v['soc'],v['android_soc']) for v in data if v['soc']!=v['android_soc']])
print(info[-400:])

