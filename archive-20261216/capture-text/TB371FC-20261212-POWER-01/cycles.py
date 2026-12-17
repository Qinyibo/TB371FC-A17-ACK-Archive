from gate2 import root,battery,run
battery('device')
folder=root/'cycles'
folder.mkdir()
for name,cmd in [('init',"""getprop |grep -E 'init.svc.*(restarting|usb|therm|power|charg)' ; grep -r -n '^service .*usb' /vendor/etc/init/ /system/etc/init/"""),('log',"""logcat -d -t 19000 -b all -v monotonic |grep -iE 'usb@1|usb-hal-1-2|android.hardware.usb|CANNOT LINK EXECUTABLE|failed to link|service not found|thermal-engine|oxygen|usb: |UsbHal' |tail -900"""),('temp',"""cat /proc/uptime;for d in /sys/class/thermal/thermal_zone*; do echo "$d $(cat "$d/type") $(cat "$d/temp")";done;top -b -n 1 -m 15""")]:
    battery('device')
    (folder/(name+'.txt')).write_text(run('shell',cmd,timeout=28)+'\n',encoding='utf8')
