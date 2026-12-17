from gate2 import run,battery,root,mode
import sys,time,subprocess as sp
label=sys.argv[1]
if label=='vendor':
    soc,uv,ua=battery('recovery',True)
    if soc<25 or uv<3650000:sys.exit('battery hold')
    t=time.monotonic()
    run('reboot',timeout=20)
elif label=='fastboot':
    t=time.monotonic()
    sp.run(['D:/TB371FC/platform-tools/fastboot.exe','-s','TB371FC-UNIT-A','reboot'],timeout=10,check=True)
else:raise ValueError(label)
def watch(*args):
    return run(*args,timeout=max(0.01,90-(time.monotonic()-t)))
try:
    watch('wait-for-device')
    print('ADB after',round(time.monotonic()-t,2),'seconds',flush=True)
    print(watch('shell','cat /proc/uptime;cat /sys/class/power_supply/mm8013/{capacity,voltage_now};getprop ro.boot.slot_suffix;getprop sys.boot_completed'),flush=True)
    print(watch('shell','if [ "$(getprop sys.boot_completed)" != 1 ];then logcat -b events -e "boot_progress_enable_screen|am_user_state_changed.*RUNNING_UNLOCKED|boot_progress_boot_complete" -m 1;fi'),flush=True)
    print(watch('shell','getprop sys.boot_completed;uptime;cat /proc/asound/pcm;cat /sys/class/power_supply/mm8013/{status,capacity,voltage_now};getprop ro.boot.slot_suffix'),flush=True)
    print('watch elapsed',round(time.monotonic()-t,2))
except sp.TimeoutExpired:
    print('90-second check expired',flush=True)
    sys.exit(2)

