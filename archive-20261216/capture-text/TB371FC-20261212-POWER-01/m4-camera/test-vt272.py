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
assert shell("getprop ro.serialno")=="TB371FC-UNIT-A"
old="7937c71a532eb9e3960c6cb7623d0213589805163fa2cf95faeab0d5652391ed"
new="e40bec5166854a1d8efca54982c9c8082f4cd6b423db3fdfe2a8e8ae8e1f8577"
def note(name):return shell("sha256sum /sys/module/"+name+"/notes/.note.gnu.build-id").split()[0]
assert note("qcom_camss")=="230b912c6bc266a60369349fe93bc989240614399cd23c437c781c3f82f3aa5a"
assert shell("sha256sum /vendor/lib/modules/qcom-camss.ko").split()[0]=="115c857d0137c413c710530047f5aac6bc138a2777f1de760d8c75abe65277c0"
assert shell("sha256sum /vendor/lib/modules/s5k4h7.ko").split()[0]=="a1eb927248eb6f558fa9c835b5687412000fb0cf79a67bddd60581cdba3df91e"
assert sys.argv[1] in ('candidate','installed')
testing=sys.argv[1]=='candidate'
assert note("s5k4h7")== (old if testing else new)
assert shell("cat /proc/sys/kernel/tainted")=="4608"
assert shell('cat /proc/sys/kernel/modules_disabled')=="0"
target="/vendor/lib/modules/s5k4h7.ko"
def apply():
    shell('set -e; test "$(cat /sys/module/qcom_camss/refcnt)" = 0; test "$(cat /sys/module/s5k4h7/refcnt)" = 0; test "$(cat /sys/bus/platform/devices/ac6a000.camss/power/runtime_status)" = suspended; test "$(cat /sys/bus/i2c/devices/20-0010/power/runtime_status)" = suspended; rmmod qcom_camss; rmmod s5k4h7; insmod '+target+'; test -L /sys/bus/i2c/drivers/s5k4h7/20-0010; insmod /vendor/lib/modules/qcom-camss.ko; ls -l /dev/media0')
    assert note("s5k4h7")== (new if testing else old)
    assert shell("cat /proc/sys/kernel/tainted")=="4608"
    assert shell("cat /proc/sys/kernel/random/boot_id")==boot
if testing:
    tmp=shell("mktemp -d /tmp/vt272.XXXXXXXX")
    assert tmp.startswith("/tmp/vt272.") and tmp.split(".")[-1].isalnum()
    target=tmp+"/s5k4h7.ko"
    adb("push","m4-camera/s5k4h7-vt272.ko",target)
    try:
        assert shell("sha256sum "+target).split()[0]=="d6ef6d5f7fabb6fffe2162f423857348ba35d71f02892620f3fadf82beb5da92"
        apply()
    finally:
        shell("rm "+target+" && rmdir "+tmp)
else:
    apply()
pm()
