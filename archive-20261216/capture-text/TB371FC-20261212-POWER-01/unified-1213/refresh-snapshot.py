import subprocess, hashlib, gzip
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'kconfig-1213'
def query(cmd):
    return subprocess.check_output([r"D:/capture/TB371FC-JELLY-FIX/android-sdk/platform-tools/adb.exe","-s","TB371FC-UNIT-A","exec-out",cmd],timeout=10)
def identity():
    assert query('cat /proc/sys/kernel/random/boot_id').strip()==b"e6685a1e-6bb1-4990-ba84-d12f71deb861"
    assert query("getprop sys.boot_completed").strip()==b"1"
    assert gzip.decompress(query("cat /proc/config.gz"))==(root/"running.config").read_bytes()
identity()
commands=[
"cat /proc/sys/kernel/random/boot_id /proc/uptime",
"cmd overlay lookup com.android.settings com.android.settings:bool/config_show_smooth_display",
"settings get system min_refresh_rate; settings get system peak_refresh_rate",
"dumpsys power | grep mWakefulness=",
"dumpsys display | grep -F 'DisplayDeviceInfo{'|cut -c1-1320 |head -1",
"dumpsys SurfaceFlinger |grep 'activeMode='|head -2",
"dumpsys SurfaceFlinger --latency |head -1",
"cat /sys/kernel/debug/dri/0/state |grep -E 'mode:|active=|enable=' |head -5"
]
with Path(__file__).with_name('refresh-144.log').open("xb") as f:
    for cmd in commands:
        f.write(b'\n$ '+cmd.encode()+b'\n'+query(cmd)+b'\n')
identity()