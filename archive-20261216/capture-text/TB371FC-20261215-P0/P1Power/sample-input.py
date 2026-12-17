from pathlib import Path
import json,subprocess as sp,shlex,time,sys,threading,re
cmd="""set -eu
test "$(cat /sys/bus/iio/devices/iio:device0/in_voltage_usb_in_i_label)" = usb_in_i
test "$(cat /sys/bus/iio/devices/iio:device0/in_voltage_usb_in_v_16_label)" = usb_in_v_16
cd /sys/class/power_supply
cat /proc/uptime
for f in mm8013/{capacity,charge_now,charge_full,charge_full_design,temp,current_now,voltage_now,status,cycle_count} pm8150b-usb-observed/online smb1396-cp/{online,status,voltage_now} tcpm-source-psy-*/{voltage_now,current_now,current_max,usb_type} /sys/bus/iio/devices/iio:device0/in_voltage_usb_in_{v_16,i}_input /sys/class/udc/*/current_speed /sys/class/typec/port0/power_operation_mode /sys/class/backlight/panel0-backlight/bl_power /sys/power/suspend_stats/{success,fail} /sys/class/devfreq/3d00000.gpu/cur_freq /sys/class/video4linux/video0/device/power/runtime_status; do
 printf '%s=' "$f"
 cat "$f"
done
dumpsys battery
printf 'framework_current='
dumpsys battery get current_now
dumpsys android.hardware.health.IHealth/default | sed -n 's/.*batteryCurrentMicroamps: \\([-0-9]*\\),.*/hal_current=\\1/p'
"""
adb=['D:/TB371FC/platform-tools/adb.exe','-s','TB371FC-UNIT-A','shell','-T','su 0 sh -c '+shlex.quote(cmd)]
start=time.monotonic()
with Path(sys.argv[1]+'.jsonl').open('x') as out:
 for i in range(int(sys.argv[2])):
  threading.Event().wait(max(0,start+i*int(sys.argv[3])-time.monotonic()))
  lines=sp.check_output(adb,timeout=8,text=True).strip().splitlines()
  fields={'uptime':float(lines[0].split()[0])}
  for line in lines[1:]:
   if '=' in line and not line.startswith(' '):
    k,v=line.split('=',1)
    fields[k]=v
   elif re.match('^  (USB powered|Charge counter|status|level|voltage|temperature|Max charging current|Max charging voltage):',line):
    k,v=line.strip().split(': ',1);fields['android/'+k]=v
  print(json.dumps(fields),file=out,flush=True)
  print(i,fields['uptime'],fields['mm8013/charge_now'],fields['mm8013/current_now'],fields['android/level'],flush=True)
