import time,threading,subprocess,shlex
cmd="""set -eu
service=$(getprop init.svc_debug_pid.vendor.tb371fc_codec2)
cd /sys/class/power_supply/mm8013
cat /proc/uptime /sys/class/video4linux/video0/device/power/runtime_status /sys/class/video4linux/video0/device/power/runtime_active_time capacity temp current_now voltage_now status
awk '{print $1,$14+$15}' /proc/$service/stat
for p in $(pidof app_process); do awk '{print $1,$14+$15}' /proc/$p/stat; done
"""
clock=time.monotonic()
with open('power-cpu.log','x') as out:
 for i in range(43):
  threading.Event().wait(max(0,clock+4*i-time.monotonic()))
  s=subprocess.check_output(['D:/TB371FC/platform-tools/adb.exe','-s','TB371FC-UNIT-A','shell','-T','su 0 sh -c '+shlex.quote(cmd)],text=True,timeout=5)
  print(' '.join(s.split()),file=out,flush=True)
  if i==0:print('Sampling',flush=True)
