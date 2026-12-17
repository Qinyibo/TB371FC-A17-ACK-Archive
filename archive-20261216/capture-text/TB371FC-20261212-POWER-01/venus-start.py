from gate2 import adb,sn,run,root
import time,runpy,subprocess as sp,sys
h=runpy.run_path('m1-kernel-gate.py')
d=root/'m2-baseline-01/services/venus-live'
d.mkdir()
state=h['fast']('getvar','all').splitlines()
for line in ['unlocked:yes','battery-soc-ok:yes','current-slot:a','slot-retry-count:a:7','slot-unbootable:a:no','slot-successful:a:no','serialno:TB371FC-UNIT-A','product:spinel','is-userspace:no']:
    h['require']('(bootloader) '+line in state,line)
t=time.monotonic()
print(h['fast']('reboot'))
run('wait-for-device',timeout=90-(time.monotonic()-t))
def obs(key):
    start=time.monotonic()-t
    s=run('shell','cat /proc/sys/kernel/random/boot_id /proc/uptime;getprop sys.boot_completed;getprop init.svc.time_daemon;ls -l /sys/class/rtc/; date -u')
    print(key,start,s,flush=True)
    (d/key).open('x').write(str(start)+'\n'+s+'\n')
obs('adb')
with (d/'boot.log').open('xb') as f:
    p=sp.Popen([adb,'-s',sn,'logcat','-b','main','-b','system','-v','monotonic','-s','Build:V','VintfObject:V','libvintf:V','vold:I','BootControlTB371FC:V','SystemServer:W','time_daemon:V','TimeService:V','time_genoff:V','update_verifier:V','PackageManager:W'],stdout=f)
    try:
        print(run('shell','logcat -b events -v monotonic -m 1 -s wm_boot_animation_done:I',timeout=48))
        obs('animation')
        print(run('shell','dumpsys window |grep -E "mCurrentFocus|mFocusedApp"'))
        if p.poll() is not None:
            raise SystemExit('logcat ended')
    finally:
        p.terminate()
        p.wait(timeout=6)
sp.run([sys.executable,'-B','-u','m2-live.py','venus01','probe'],check=True)
run('shell','input keyevent KEYCODE_SLEEP')
