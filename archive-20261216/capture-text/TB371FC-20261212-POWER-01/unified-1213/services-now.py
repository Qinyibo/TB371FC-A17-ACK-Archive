from pathlib import Path
import subprocess,time,sys
folder=Path(__file__).parent / sys.argv[1]
folder.mkdir()
def capture(name,cmd):
    run=subprocess.run([r"D:/capture/TB371FC-JELLY-FIX/android-sdk/platform-tools/adb.exe","-s","TB371FC-UNIT-A","shell",cmd],capture_output=True,timeout=30)
    (folder/(name+'.stdout')).write_bytes(run.stdout)
    (folder/(name+'.stderr')).write_bytes(run.stderr)
    print(name,run.returncode,len(run.stdout),len(run.stderr))
    run.check_returncode()
    return run.stdout
stamp="cat /proc/sys/kernel/random/boot_id;cat /proc/uptime;getprop sys.boot_completed"
start=capture("start",stamp)
capture('hidl','lshal list -i -p -S --neat')
capture('binder','service list')
capture('init','getprop | grep -E "^\\[init.svc\\."')
end=capture('end',stamp)
assert start.splitlines()[0]==end.splitlines()[0]
