from pathlib import Path
import hashlib,subprocess,sys,shlex
def adb(*args,timeout=12):
    cmd=[r"D:/capture/TB371FC-JELLY-FIX/android-sdk/platform-tools/adb.exe",'-s','TB371FC-UNIT-A',*args]
    r=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=timeout)
    msg=r.stdout.decode(errors="replace").strip()
    if msg:print(msg,flush=True)
    r.check_returncode()
    return msg
def shell(script,timeout=12):return adb('shell',script,timeout=timeout)
def pm():
    shell("cat /sys/bus/i2c/devices/20-0010/power/runtime_status /sys/bus/platform/devices/ac6a000.camss/power/runtime_status")
boot=shell("cat /proc/sys/kernel/random/boot_id")
assert boot=="e6685a1e-6bb1-4990-ba84-d12f71deb861"
assert shell("getprop ro.boot.slot_suffix")=="_a"
assert shell("stat -f -c %T /tmp")=="tmpfs"
pm()
exe=Path('m4-camera')/sys.argv[1]
sha=hashlib.sha256(exe.read_bytes()).hexdigest()
tmp=shell("mktemp -d /tmp/tb371fc-rear.XXXXXXXX")
assert tmp.startswith('/tmp/tb371fc-rear.') and tmp.split('/')[-1].replace('tb371fc-rear.','').isalnum()
dest=tmp+'/test'
try:
    adb("push",str(exe),dest)
    assert shell("sha256sum "+dest).split()[0]==sha
    shell("chmod 700 "+dest)
    shell("timeout 24 strace -e trace=ioctl -e status=failed -e raw=ioctl "+dest+" /dev/media0",timeout=30)
finally:
    shell("rm "+dest+" && rmdir "+tmp)
    assert shell("cat /proc/sys/kernel/random/boot_id")==boot
    pm()
