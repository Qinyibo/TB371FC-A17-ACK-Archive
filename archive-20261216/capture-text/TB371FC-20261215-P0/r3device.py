import subprocess as sp,sys,time,hashlib,json,re,base64,shlex
from pathlib import Path
adb=['D:/TB371FC/platform-tools/adb.exe','-s','TB371FC-UNIT-A']
def sh(cmd,timeout=10):
 p=sp.run(adb+['shell','-T','set -eo pipefail; '+cmd],capture_output=True,timeout=timeout)
 if p.returncode or p.stderr:raise RuntimeError((cmd,p.returncode,p.stderr[-300:],p.stdout[-250:]))
 return p.stdout.decode('utf8','replace').strip()
def root(cmd):return sh("su 0 sh -c "+shlex.quote("set -eo pipefail; "+cmd))
def check(condition,msg):
 if not condition: raise ValueError(msg)
def log(f,data):
 with open(f,'a',encoding='utf8') as out:out.write(json.dumps(data,ensure_ascii=False)+'\n')
def groups():
 return root('for t in 20176 20276 20035 19617 19670; do echo $t; cat /proc/$t/comm /proc/$t/cgroup; chrt -p $t; done')
def snap():
 return root("cat /proc/uptime /dev/cpuctl/{top-app,foreground}/cpu.uclamp.min /sys/devices/system/cpu/cpufreq/policy*/scaling_{min,cur}_freq /sys/class/devfreq/3d00000.gpu/{min,cur}_freq /sys/class/power_supply/mm8013/{current_now,capacity,voltage_now,temp}")
def display():
 sf=sh('dumpsys SurfaceFlinger')
 return [l.strip() for l in sf.splitlines() if re.search(r'activeMode=|Failed to .*commit frames|Total frames count|fourcc/mod:|SF duration:',l)]
def logs(name):
 for tag,txt in [('k',root('dmesg')),('l',sh('logcat -b all -v monotonic -d -s hwc-drm drm_hwcomposer HWC2 HwcComposer SurfaceFlinger minigbm gralloc MESA Mesa Camera3-Device CameraService Camera3-OutputStream TB371FC-Power libperfmgr'))]:
  rows=[l for l in txt.splitlines() if re.search('drm|atomic|dpu|msm|gpu|hwc|mesa|modifier|camera|gralloc|SurfaceFlinger|perfmgr|TB371FC-Power',l,re.I) and re.search(r'error|fail|fault|timeout|invalid|underflow|timed out|reject|cannot|unsupported|modifier|corrupt| [EF] ',l,re.I)]
  Path(name+tag+'.txt').write_text('\n'.join(rows),encoding='utf8')
  print(tag,len(rows),txt[:42],txt[-95:])
