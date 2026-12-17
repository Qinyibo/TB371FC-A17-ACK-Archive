from pathlib import Path
import sys,time
sys.path.insert(0,str(Path(__file__).resolve().parents[4]))
from gate2 import run,battery
s,v,_=battery("device")
if s<10 or v<3650000: raise SystemExit("power")
old=run("shell","cat /proc/sys/kernel/random/boot_id")
if old!="0f279c75-e3e1-4181-8c1a-39e539b693f1": raise SystemExit("other boot")
if run("shell","getprop sys.boot_completed;getprop ro.boot.slot_suffix;bootctl is-slot-marked-successful 0;settings get global airplane_mode_on;settings get global wifi_on").split()!=["1","_a","1","0","1"]:raise SystemExit("state changed")
trace=run("shell",'dmesg |grep -Ei "PM: suspend (entry|exit)|mhi.*(Error loading firmware|Direct firmware load)|ath11k.*(failed to power up|failed to resume|failed to early resume|timeout while waiting)"')
if "ath11k/QCA6390/hw2.0/amss.bin failed with error -2" not in trace:raise SystemExit("missing evidence")
with open("wifi-s2idle-21.txt","x") as f:
    print(old,trace,run("shell","cat /sys/module/firmware_class/parameters/path;echo;cat /sys/bus/pci/devices/0000:01:00.0/{power_state,current_link_speed,current_link_width,power/runtime_status}"),file=f)
run("reboot",timeout=20)
t=time.monotonic()
run('wait-for-device',timeout=90)
print("attached",time.monotonic()-t)
print(run("shell","cat /proc/sys/kernel/random/boot_id /proc/uptime; getprop sys.boot_completed;cat /proc/asound/pcm"))
