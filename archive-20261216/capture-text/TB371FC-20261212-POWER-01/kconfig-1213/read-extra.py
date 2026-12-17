from pathlib import Path
import subprocess,gzip,hashlib
out=Path(__file__).resolve().parent
def shell(s):
 r=subprocess.run([r"D:/capture/TB371FC-JELLY-FIX/android-sdk/platform-tools/adb.exe","-s","TB371FC-UNIT-A","exec-out",s],stdout=subprocess.PIPE,timeout=20,check=True)
 return r.stdout
boot=shell("cat /proc/sys/kernel/random/boot_id").strip()
assert boot==b"e6685a1e-6bb1-4990-ba84-d12f71deb861"
assert shell("getprop ro.boot.slot_suffix").strip()==b"_a"
assert shell("getprop sys.boot_completed").strip()==b"1"
config=gzip.decompress(shell("cat /proc/config.gz"))
assert config==(out/'running.config').read_bytes()
assert config.count(b'CONFIG_')>8000
for file,cmd in {
"running.config":None,
"proc-modules.txt":"cat /proc/modules | cut -d\" \" -f1-5",
"sys-modules.txt":"ls /sys/module/",
"suspend.txt":"uname -r; cat /proc/uptime; cat /sys/power/state /sys/power/mem_sleep; ls /sys/power; cat /sys/power/suspend_stats/*; getprop ro.build.version.sdk; getprop ro.product.first_api_level; getprop ro.vendor.api_level; getprop ro.board.api_level; getprop ro.boot.hardware; getprop ro.boot.slot_suffix; getprop init.svc.system_suspend; getprop init.svc.suspend; pidof system_suspend; getprop init.svc.cpustatsd; cat /sys/kernel/mm/lru_gen/enabled /sys/block/zram0/comp_algorithm /sys/devices/system/cpu/online; cat /proc/swaps",
"modules-files.txt":"find /lib/modules /vendor/lib/modules -type f -name \"*.ko\"",
"camera07.txt":"logcat -d --pid=27352 -v brief | grep GCH_",
"wakelock-errors.txt":"logcat -d -b all -v brief | grep -Ei \"/sys/power/wake_(un)?lock|SystemSuspend.*(fail|error|denied)|wake_lock.*No such\" | grep -v adbd | tail -28",
}.items():
 if file in ("running.config","proc-modules.txt","sys-modules.txt"): continue
 data=shell(cmd)
 p=out/file
 with p.open("xb") as f:f.write(data)
 print(file,len(data),hashlib.sha256(data).hexdigest())
assert boot==shell("cat /proc/sys/kernel/random/boot_id").strip()
