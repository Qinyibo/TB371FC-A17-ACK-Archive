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
import tarfile,re
file=Path("m4-camera/a17-abi01.tar")
with tarfile.open(file) as t:
    names=t.getnames()
    assert all(x.isreg() and re.fullmatch(r'[A-Za-z0-9_][a-zA-Z0-9_+.@-]*',x.name) for x in t.getmembers())
assert len(names)==39
tmp=shell("mktemp -d /tmp/tb371fc-abi.XXXXXXXX")
assert re.fullmatch(r'/tmp/tb371fc-abi\.[A-Za-z0-9]+',tmp)
try:
    adb("push",str(file),tmp+"/payload")
    assert shell("sha256sum "+tmp+"/payload").split()[0]==hashlib.sha256(file.read_bytes()).hexdigest()
    shell("cd "+tmp+" && tar xf payload && sha256sum -c SHA256SUMS && chmod 700 check")
    shell("cd "+tmp+" && LD_LIBRARY_PATH="+tmp+":/vendor/lib64/a17-hals:/vendor/lib64 ./check")
finally:
    shell("cd "+tmp+" && rm -f payload "+" ".join(names)+" && cd / && rmdir "+tmp)
    assert shell("cat /proc/sys/kernel/random/boot_id")==boot
