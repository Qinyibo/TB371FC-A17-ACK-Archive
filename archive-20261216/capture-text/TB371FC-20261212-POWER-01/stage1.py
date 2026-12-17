from gate import battery,run,root,sys,time
from pathlib import Path
out=root/sys.argv[1]
battery('device')
out.mkdir()
def save(name,cmd):
    battery('device')
    data=run('shell',cmd,timeout=12)
    (out/name).write_text(data+'\n',encoding='utf-8')
def state():
    fields=run('shell',"""set -eu;cd /sys/class/power_supply/mm8013;cat voltage_now capacity current_now /proc/uptime;for p in hwservicemanager system_server;do pid=$(pidof "$p");cat "/proc/$pid/stat";done""").splitlines()
    if int(fields[0])<3550000: raise SystemExit('Undervoltage '+fields[0])
    procs=[s.split() for s in fields[4:]]
    if len(procs)!=2:raise RuntimeError('pid count')
    return [float(fields[3].split()[0]), *map(int,fields[:3]), *[int(p[0]) for p in procs], *[int(p[13])+int(p[14]) for p in procs]]
save("services.txt", """getprop sys.boot_completed;getprop init.svc.vendor.fps_hal;getprop init.svc.vendor.tb371fc_qseecomd;getprop vendor.sys.listeners.registered;getprop init.svc.vendor.gatekeeper-1-0;pm list features |grep -E "fingerprint|biometric";service list|grep -E "fingerprint|biometric";dmesg |grep -iE "fps_hal|goodix|TB371FC_FP_|qseecomd" |tail -45;cat /proc/uptime""")
save('ps.txt','ps -A -o PID,PPID,NAME,%CPU,STAT|grep -iE "fingerprint|biometric|hwservicemanager|system_server|qseecom|fps_hal|gatekeeper|logd|init$"')
save('top.txt','top -b -n 1 -m 16')
save('fingerprint.txt',"""logcat -t 240 -b system -b main -v monotonic |grep -iE 'fingerprint|biometric|hwservicemanager|HidlToAidlSensorAdapter'|head -150;cat /proc/uptime""")
hz=int(run('shell','getconf CLK_TCK'))
prev=state()
with (out/'cpu.csv').open('w') as f:
    print('uptime,uv,soc,ua,hw_pid,system_pid,hw_pct,system_pct',file=f)
    start=time.monotonic()
    for i in range(1,int(sys.argv[2])+1):
        import threading
        threading.Event().wait(max(0,start+5*i-time.monotonic()))
        cur=state()
        if cur[4:6]!=prev[4:6]:raise RuntimeError("pid changed")
        stat=cur[:6]+[round((cur[k]-prev[k])*100/hz/(cur[0]-prev[0]),2) for k in [6,7]]
        print(*stat,sep=',',file=f,flush=True)
        print(stat,flush=True)
        prev=cur
save('end.txt',"""logcat -b main -b system -t 1200 -v tag |grep -iE 'fingerprint HAL not available|Since android.hardware.biometrics' |wc -l;cat /proc/uptime""")

