import sys, subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[4]))
from gate2 import run
cmds = [
    "cat /proc/sys/kernel/random/boot_id /proc/uptime;getprop ro.boot.slot_suffix;getprop ro.zygote;getprop ro.vendor.api_level;getprop ro.vendor.build.security_patch; getprop sys.use_memfd;getprop sys.boot_completed;getprop init.svc.bootanim;getprop ro.hardware.egl;getprop ro.hardware.vulkan;cat /proc/asound/pcm;bootctl is-slot-marked-successful 0",
    'mount |grep -E " /vendor | /data | /sys/fs/pstore "',
    'ls -l /sys/fs/pstore;dmesg |grep -iE "ramoops|pstore|adsp.b[0-9]+.*-2|sound.*-517"|head -20',
    'service list |grep -E "android.hardware.(boot.IBoot|security.keymint|gatekeeper.IGate|graphics.allocator|graphics.composer|sensors.ISensors|audio.core)"',
    'logcat -b crash -d|grep -E "Failed to create ashmem|ABI: |Abort message:|Cmdline:"|tail -10',
    'logcat -b main -d -t 6000|grep -F "audio_effects_config.xml not found" |grep -v adbd|tail -3',
    'cat /sys/class/power_supply/mm8013/capacity /sys/class/power_supply/mm8013/voltage_now'
]
with open("native14-live.txt","x",encoding="utf8") as f:
    for c in cmds:
        print("$",c,file=f)
        print(run("shell",c,timeout=20),file=f,flush=True)
print('evidence recorded')
