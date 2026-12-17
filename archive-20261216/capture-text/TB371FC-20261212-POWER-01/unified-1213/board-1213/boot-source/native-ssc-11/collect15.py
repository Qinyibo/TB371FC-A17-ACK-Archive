from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[4]))
from gate2 import run
cmds=[
'cat /proc/sys/kernel/random/boot_id /proc/uptime;getprop sys.boot_completed;getprop init.svc.bootanim;pidof system_server;getprop ro.zygote;getprop ro.product.cpu.abilist;getprop sys.use_memfd;getprop |grep dalvik.vm.heap;getprop |awk "/restarting/ {print}"',
'dumpsys activity users |grep -E "User #0|RUNNING_UNLOCKED"|head -2;dumpsys window |grep -E "mCurrentFocus=|mFocusedApp=" |head -2;bootctl is-slot-marked-successful 0',
'cmd wifi status |grep -oE "Wifi is enabled|Wifi is disabled|Wifi is connected|Wifi is not connected|Supplicant state: [A-Z_]+";ping -c 3 -W 2 223.5.5.5|tail -3',
'dumpsys -t 3 bluetooth_manager |grep -E "^  State:";ps -A -o PID,NAME,TIME,STAT|grep bluetooth;ls -lZ /dev/rfkill;cat /sys/class/rfkill/rfkill*/{name,state}',
'getprop init.svc.vendor.audio-hal-aidl;getprop init.svc.vendor.audio-effect-hal-aidl;getprop init.svc.audioserver; cat /proc/asound/pcm; for r in /sys/class/remoteproc/remoteproc*; do cat "$r/name" "$r/state";done;dmesg |grep -E "QS_INDEX_OK|adsp.b[0-9]+.*-2|sound.*-517"|tail -10',
'dumpsys sensorservice|grep "h/w sensors";ls -l /sys/bus/platform/drivers/ramoops;cat /sys/module/pstore/parameters/backend;ls -l /sys/fs/pstore;getprop ro.vendor.build.security_patch;getprop ro.boot.slot_suffix;getprop ro.boot.verifiedbootstate;getenforce',
'logcat -b events -d |grep -E "boot_progress_(system_run|enable_screen|ams_ready)"|tail -10;logcat -b crash -d|grep -E "Failed to create ashmem|java.lang.OutOfMemoryError" |cut -c1-205|tail -9',
'cat /sys/class/power_supply/mm8013/{capacity,voltage_now,temp}'
]
with open(sys.argv[1],"x",encoding="utf8") as f:
    for c in cmds:
        print("$",c,file=f)
        print(run("shell",c,timeout=20),file=f,flush=True)
print("collected",sys.argv[1])
