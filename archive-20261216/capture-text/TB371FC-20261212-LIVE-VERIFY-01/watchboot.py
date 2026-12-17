import subprocess as sp,time,pathlib,sys
root=pathlib.Path(__file__).resolve().parent
adb=['D:/capture/TB371FC-JELLY-FIX/android-sdk/platform-tools/adb.exe','-s','TB371FC-UNIT-A']
t=time.monotonic()
def run(*args):
    sp.run([*adb,*args],check=True,timeout=90-(time.monotonic()-t))
try:
    run('wait-for-device')
    print('adb seconds',round(time.monotonic()-t,2),flush=True)
    run('shell','if [ "$(getprop sys.boot_completed)" != 1 ]; then logcat -b events -e "boot_progress_enable_screen|am_user_state_changed.*RUNNING_UNLOCKED" -m 1; fi')
    run('shell','getprop sys.boot_completed; uptime; cat /proc/asound/cards /proc/asound/pcm;cat /sys/class/power_supply/mm8013/{capacity,voltage_now}; getprop ro.boot.slot_suffix')
    print('elapsed',round(time.monotonic()-t,2))
except sp.TimeoutExpired:
    print('90s boot deadline')
    sp.run([adb[0],'devices','-l'],timeout=5,check=True)
    sp.run(['D:/TB371FC/platform-tools/fastboot.exe','devices','-l'],timeout=5,check=True)
    sys.exit(1)

