"""Collect charger and fuel gauge attributes via read-only ADB, preserving missing fields."""
import csv, time, sys
from threading import Event
from gate2 import battery,root,run
out=root/sys.argv[1]
out.mkdir()
read=r"""set -eu
echo uptime=$(cut -d' ' -f1 /proc/uptime)
for supply in /sys/class/power_supply/*; do
    for prop in status capacity current_now voltage_now charge_now temp charge_type input_suspend charging_enabled online current_max input_current_limit usb_type; do
        if test -f "$supply/$prop"; then
            echo "${supply##*/}.$prop=$(cat "$supply/$prop")"
        else
            echo "${supply##*/}.$prop=NA"
        fi
    done
done
echo brightness=$(cat /sys/class/backlight/panel0-backlight/brightness)
for p in hwservicemanager system_server;do
    pid=$(pidof "$p")
    echo "$p=$(cat /proc/$pid/stat)"
done
dumpsys battery | awk '$1=="level:" || $1=="status:" || $1=="voltage:" {print "framework."$1"="$2}'"""
battery("device")
hz=int(run("shell","getconf CLK_TCK"))
start=time.monotonic()
prev={}
with (out/"metrics.csv").open("x",newline="") as f:
    for i in range(63):
        Event().wait(max(0,start+5*i-time.monotonic()))
        row=dict(x.split("=",1) for x in run("shell",read).splitlines())
        t=float(row["uptime"])
        for p in ("hwservicemanager","system_server"):
            stat=row.pop(p).split()
            pid=stat[0]
            ticks=int(stat[13])+int(stat[14])
            if i:
                pt,ppid,pticks=prev[p]
                if pid!=ppid:raise SystemExit("PID changed "+p)
                row[p]=round((ticks-pticks)*100/(hz*(t-pt)),3)
            else:
                row[p]="NA"
            prev[p]=(t,pid,ticks)
        if not i:
            w=csv.DictWriter(f,fieldnames=list(row))
            w.writeheader()
        w.writerow(row)
        f.flush()
        print(t,row["mm8013.capacity"],row["mm8013.voltage_now"],row["mm8013.current_now"],row["mm8013.status"],row["mm8013.charge_now"],flush=True)
        if int(row["mm8013.voltage_now"])<3550000 or int(row["mm8013.capacity"])<5:raise SystemExit("MM8013 HOLD")
