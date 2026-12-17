import subprocess, hashlib, gzip
from pathlib import Path
root=Path(__file__).resolve().parent
def query(cmd):
    return subprocess.check_output([r"D:/capture/TB371FC-JELLY-FIX/android-sdk/platform-tools/adb.exe","-s","TB371FC-UNIT-A","exec-out",cmd],timeout=10)
def identity():
    assert query('cat /proc/sys/kernel/random/boot_id').strip()==b"e6685a1e-6bb1-4990-ba84-d12f71deb861"
    assert query("getprop sys.boot_completed").strip()==b"1"
    assert gzip.decompress(query("cat /proc/config.gz"))==(root/"running.config").read_bytes()
identity()
commands=[
"cat /proc/uptime", "cat /sys/kernel/security/lsm", "getenforce",
"cat /proc/cmdline | tr ' ' '\\n' | grep -E '^(lsm|security|selinux|androidboot.selinux)='",
"cat /sys/kernel/mm/transparent_hugepage/enabled", "cat /sys/devices/system/cpu/{possible,present,online}", "cat /sys/devices/system/node/online",
"cat /proc/self/mountinfo|grep -E 'cgroup| /vendor '",
"cat /sys/fs/cgroup/cgroup.controllers /sys/fs/cgroup/cgroup.subtree_control", "cat /proc/pressure/memory",
"cat /sys/power/state /sys/power/mem_sleep /sys/power/suspend_stats/{success,fail,last_failed_dev}",
"ls /sys/power", "getprop init.svc.system_suspend", "ls -l /proc/$(pidof android.system.suspend-service)/fd | grep /sys/power/", 
"getprop init.svc.cpustatsd", "ls /sys/fs/bpf/cpustats", "ls /sys/fs/bpf/wakeupsources", 
"cat /sys/block/zram0/comp_algorithm /proc/swaps",
"for p in /dev/uhid /dev/uinput /sys/kernel/mm/lru_gen/enabled /sys/module/suspend/parameters/pm_fs_abort /dev/cpuctl/cpu.uclamp.min /sys/fs/cgroup/cpu.uclamp.min /sys/power/wake_lock /sys/power/wake_unlock /sys/class/android_usb/android0/state /sys/fs/pstore /dev/pmsg0; do if test -e $p; then echo present $p; else echo absent $p; fi; done",
"cat /proc/meminfo |grep -E '^(MemTotal|AnonHugePages|HugePages_Total|SwapTotal|CmaTotal)'", 
"getprop init.svc.vendor.camera-provider-2-4", "getprop|grep 'init.svc.'|grep 'restarting'",
"find /vendor/lib/modules -name '*.ko' -exec sha256sum {} +"]
with (root/"live-check.txt").open("xb") as f:
    for cmd in commands:
        f.write(b'\n$ '+cmd.encode()+b'\n'+query(cmd)+b'\n')
identity()
print(hashlib.sha256((root/"live-check.txt").read_bytes()).hexdigest())