from gate2 import battery,root,run
battery('device')
p=root/'usb-idle'
for name,cmd in [('state','''cat /proc/uptime
cat /sys/class/typec/port0/{power_role,power_operation_mode}
cat /sys/class/power_supply/*/uevent
cat /sys/class/udc/*/state
ls /sys/firmware/devicetree/base/soc@0/spmi@c440000/pmic@2/
cat /vendor/etc/init/init.tb371fc.power.rc
cat /sys/module/tb371fc_smb1396_pps/parameters/enable
dumpsys thermalservice | head -20
getprop init.svc.vendor.fps_hal
getprop init.svc.tb371fc_qseecomd
getprop init.svc.health-hal-2-1
dumpsys battery
dumpsys activity service com.android.systemui/.SystemUIService BatteryController|grep -E 'mLevel=|mCharging='''+"'"),('events',"""dmesg |awk '$1=="[" && $2+0>=1333.11 || $1 ~ /^\\[[0-9]/ && substr($1,2)+0>=1333.11' |grep -iE 'healthd|health_default|fps_hal|qseecomd|mm8013|smb1396|charg|thermal|exited with|SIGSEGV|power_supply|typec|tcpm'""")]:
    battery('device')
    (p/(name+'.txt')).open('x',encoding='utf8').write(run("shell",cmd,timeout=18)+'\n')
