from gate2 import adb,root,sn
import csv,sys,time,subprocess as sp
from threading import Event
from pathlib import Path
dest=root/'pd2'/sys.argv[1]
dest.mkdir()
wifi="<LAN-IP>:39557"
boot="94254ec6-b6b8-4f94-a2ad-d255fabe4145"
def read(s):
    return sp.check_output([adb,'-s',wifi,'shell',s],timeout=7,text=True).strip().splitlines()
listing=sp.check_output([adb,'devices','-l'],timeout=5,text=True)
(dest/'devices.txt').write_text(listing)
if not any(x.split()[:2]==[wifi,'device'] for x in listing.splitlines()):sys.exit("no wireless adb")
if read("getprop ro.serialno;cat /proc/sys/kernel/random/boot_id")!=[sn,boot]:sys.exit('session mismatch')
if ''.join(''.join(read('od -An -tx1 /sys/module/qcom_pmic_tcpm/notes/.note.gnu.build-id')).split())[-40:]!='899f996d24c7290a2c945f3f6be0a3db0a6e5818':sys.exit("driver changed")
probe="""set -eu
cd /sys/class/power_supply/mm8013
cut -d' ' -f1 /proc/uptime
cat capacity voltage_now current_now status charge_now temp
cat /sys/class/backlight/panel0-backlight/brightness /sys/class/power_supply/pm8150b-usb-observed/online
cat /sys/class/typec/port0/power_operation_mode /sys/class/power_supply/tcpm*/{usb_type,voltage_now,current_max} /sys/class/power_supply/smb1396-cp/{online,status}
awk '$NF=="vbus-change" || $NF=="sig-tx" || $NF=="msg-rx" || $NF=="cc-state-change" || $NF=="msg-tx-failed" {n=0;for(i=2;i<=9;i++)n+=$i;a[$NF]=n}END{print a["vbus-change"];print a["sig-tx"];print a["msg-rx"];print a["cc-state-change"];print a["msg-tx-failed"]}' /proc/interrupts
dumpsys battery | awk '$1=="level:" || $1=="status:" || $1=="voltage:" {print $2}'
for supply in /sys/class/power_supply/*; do
for prop in charge_type input_suspend charging_enabled input_current_limit;do
if test -f "$supply/$prop"; then echo "${supply##*/}.$prop=$(cat "$supply/$prop")";fi
done
done"""
def trace():
    data=read('cat /sys/kernel/debug/usb/tcpm-*/log')
    if data:
        with (dest/'tcpm.log').open('a') as f:f.write('\n'.join(data)+'\n')
    return sum(' -> SNK_UNATTACHED [' in l and 'pending' not in l and 'HARD_RESET' in l for l in data)
cols='uptime soc uv ua status uah temp brightness online mode type tcpm_uv tcpm_max cp_online cp_status vbus hard rx cc txfail android_status android_soc android_mv extra'.split()
with (dest/'readings.csv').open('x',newline='') as f:
    w=csv.writer(f);w.writerow(cols)
    start=time.monotonic();testing=None;prev=None;cc_losses=0
    for i in range(480):
        Event().wait(max(0,start+5*i-time.monotonic()))
        v=read(probe)
        if len(v)<23:sys.exit('incomplete '+str(v))
        w.writerow(v[:23]+[' '.join(v[23:])]);f.flush()
        now=float(v[0]);irq,hard=int(v[15]),int(v[16])
        if int(v[1])<5 or int(v[2])<3550000:sys.exit('HOLD MM8013')
        if int(v[6])>=420:sys.exit('HOLD temperature')
        if not i:irq0,hard0=irq,hard
        if hard-hard0>2 or irq-irq0>6:sys.exit('HOLD repeated reset or VBUS loss')
        if prev and prev[8]=='1' and v[8]=='0' and testing is not None:sys.exit('HOLD USB fell again')
        if irq!=irq0 or hard!=hard0 or i%6==0:
            cc_losses+=trace()
            if cc_losses>=2:sys.exit('HOLD repeated detach')
        if testing is None and v[8]=='1' and (irq>irq0 or v[9]!='default') and (hard>hard0 or v[9]!='default'):
            testing=now
        print(' '.join(v[:10]+v[15:23]),flush=True)
        if testing is not None and now-testing>=330:
            print('new supply window complete',flush=True)
            break
        prev=v

