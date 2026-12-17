from gate2 import adb,sn,run,root
import runpy,time,subprocess as sp,sys
h=runpy.run_path('m1-kernel-gate.py')
d=root/'m2-baseline-01'/'reboot02'
d.mkdir()
h['check_power']()
first=run('shell','cat /proc/sys/kernel/random/boot_id /proc/uptime')
print(first,flush=True)
h['require'](first.split()[0]=='f29b8ea7-f157-487d-89fa-f27573357003' and float(first.split()[1])>450,'boot gate')
run('reboot','bootloader',timeout=30)
meta=h['fastcheck']()
(d/'slot.txt').write_text(str(meta))
start=time.monotonic()
print(h['fast']('reboot'))
run('wait-for-device',timeout=90)
def event(name):
    elapsed=time.monotonic()-start
    msg=run('shell','cat /proc/sys/kernel/random/boot_id /proc/uptime;getprop sys.boot_completed')
    print(name,elapsed,msg,flush=True)
    with (d/'events.txt').open('a') as f:
        print(name,elapsed,msg,file=f)
event('adb')
tags='Build:V VintfObject:V libvintf:V vold:I BootControlTB371FC:V ActivityTaskManager:I ActivityManager:I WindowManager:W init:I SystemServer:W time_daemon:V time_genoff:V update_verifier:V'.split()
with (d/'boot.txt').open('xb') as output:
    proc=sp.Popen([adb,'-s',sn,'logcat','-b','main','-b','system','-v','monotonic','-s',*tags],stdout=output)
    try:
        run('shell','timeout 55 getprop -w sys.boot_completed',timeout=60)
        event('boot')
        print(run('shell','getprop sys.boot_completed;bootctl is-slot-marked-successful 0;am get-started-user-state 0;getprop ro.boottime.init.mount_all.early'))
        print(run('shell','dumpsys window | grep -E "mCurrentFocus|mFocusedApp"'))
        print(run('shell','cat /sys/module/tb371fc_smb1396_pps/parameters/enable /sys/class/power_supply/smb1396-cp/online'))
        if proc.poll() is not None:
            raise SystemExit('logcat terminated')
    finally:
        proc.terminate()
        proc.wait(timeout=5)
run('shell','input keyevent KEYCODE_SLEEP')
sp.run([sys.executable,'-B','-u','m2-live.py','native02','probe'],check=True)
