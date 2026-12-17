import wireless_events as w,shlex
v=w.devices()
e=w.endpoints(w.call('mdns','services'))
if not e:raise RuntimeError('no paired TLS')
guid,addr=e
l=next(k for k in v if k==addr or k.split('.')[0]==guid)
verified=w.verify(l,w.identity(w.SERIAL) if w.SERIAL in v else None)
print('TLS online, cable',w.SERIAL in v)
def read(s):return w.call('-s',l,'shell','-T','su 0 sh -c '+shlex.quote(s),timeout=8)

import json,sys,datetime as dt,time,threading
from pathlib import Path
root=Path("Antutu01")
root.mkdir(exist_ok=True)
cmd="""set -e
cat /proc/uptime /sys/devices/system/cpu/online /sys/devices/system/cpu/cpufreq/policy{0,4,7}/{scaling_cur_freq,scaling_max_freq} /sys/class/devfreq/3d00000.gpu/{cur_freq,max_freq} /sys/class/thermal/thermal_zone{7,8,9,10,11,12,13,14,15,24}/temp /sys/class/power_supply/mm8013/{capacity,temp,current_now,voltage_now} /proc/pressure/memory /proc/pressure/io /proc/pressure/cpu
pidof system_server
pidof surfaceflinger
cat /sys/class/net/wlan0/operstate
cat /proc/stat |head -1
cat /proc/meminfo |grep -E '^(MemAvailable|SwapFree):'
"""
fields="uptime online little lim0 big lim4 prime lim7 gpu glim t4 t5 t6 t7 b4 b5 b6 b7 gt gb soc bat ibat vbat memsome memfull ios io cpu cpufull system sf wlan stat avail swap".split()
def frame():
 raw=read(cmd)
 a=raw.splitlines()
 if len(a)!=len(fields):raise RuntimeError((len(a),len(fields),a[-9:]))
 j=dict(zip(fields,a))
 for k in fields[2:24]: j[k]=int(j[k])
 j['uptime']=float(a[0].split()[0])
 for k in fields[24:30]: j[k]=float(j[k].split()[1].split('=')[1])
 j['temp']=max(j[k] for k in fields[10:18])
 j['gtemp']=max(j['gt'],j['gb'])
 j['watts']=round(j['ibat']*j['vbat']/1e12,2)
 j['avail']=int(j['avail'].split()[1])
 j['swap']=int(j['swap'].split()[1])
 j['wall']=dt.datetime.now().isoformat(timespec='seconds')
 return j
def residency(stage):
 s=read("cat /proc/uptime; for p in /sys/devices/system/cpu/cpufreq/policy*/stats/time_in_state /sys/class/devfreq/3d00000.gpu/trans_stat;do if test -r \"$p\";then echo \"$p\";cat \"$p\";fi;done")
 (root/(stage+".txt")).write_text(s)
timer=threading.Event()
start=time.monotonic()
tag=sys.argv[1]
with (root/(tag+".jsonl")).open("x",buffering=1) as f:
 residency(tag+"-begin")
 for i in range(300):
  if (root/(tag+".stop")).exists():break
  j=frame()
  if i==0: initial=j
  if j['uptime']<initial['uptime'] or (j['system'],j['sf'])!=(initial['system'],initial['sf']):raise RuntimeError('device or framework restarted')
  print(json.dumps(j),file=f)
  if i%12==0 or j['temp']>=85000 or j['bat']>=420: print(i,j['wall'],j['prime'],j['gpu'],j['temp'],j['gtemp'],j['bat'],j['watts'],flush=True)
  timer.wait(max(0,start+5*(i+1)-time.monotonic()))
 residency(tag+"-end")
 print("finished",flush=True)
