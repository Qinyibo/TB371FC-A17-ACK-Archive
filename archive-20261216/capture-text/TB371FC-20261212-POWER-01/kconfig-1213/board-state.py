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
"service list | grep -E 'android[.]hardware[.]'|cut -c1-162", "ls /vendor/etc/vintf/manifest |wc -l", "cat /sys/class/power_supply/mm8013/{status,capacity}", "getprop sys.usb.state",
"cat /sys/class/udc/*/{current_speed,maximum_speed,state}", "ls /sys/class/typec", "cat /sys/class/typec/port0/{data_role,power_role,power_operation_mode}",
"ls /sys/class/drm", "grep -E 'fat|fuse|overlay|incfs' /proc/filesystems", "ls /system/bin/*exfat*", 
"cat /sys/devices/system/cpu/cpufreq/policy*/scaling_governor", 
"for p in /proc/device-tree/soc*/usb@a6f8800/usb@a600000/{dr_mode,maximum-speed,phy-names} /proc/device-tree/soc*/phy@88e8000/status /proc/device-tree/soc*/display-subsystem@ae00000/displayport-controller@ae90000/status;do echo $p; tr '\\0' ' ' < $p;echo;done",
"cat /sys/devices/system/cpu/cpuidle/current_governor", "cat /sys/power/suspend_stats/{success,fail}",
"cat /proc/uptime", "ls /dev/video*","ls /sys/class/thermal/thermal_zone*/type |wc -l"
]
with (root/"board-state.txt").open("xb") as f:
    for cmd in commands:
        f.write(b'\n$ '+cmd.encode()+b'\n'+query(cmd)+b'\n')
identity()