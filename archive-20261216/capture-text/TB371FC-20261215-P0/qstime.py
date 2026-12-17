from p01device import sh,check,adb,sp,Path,time,log,root
import sys,base64
cfg="""buffers { size_kb: 32768 fill_policy: DISCARD }
duration_ms: 15500
data_sources { config { name: "android.surfaceflinger.frametimeline" } }
data_sources { config { name: "linux.ftrace" ftrace_config { ftrace_events: "drm/drm_vblank_event" atrace_categories: "gfx" atrace_categories: "view" } } }
"""
def check_time(ns):
 sf=sh("dumpsys SurfaceFlinger | grep -E 'activeMode=|SF duration:'")
 assert sf.count('SF duration:   %d ns'%ns)==3 and sf.count('app duration:  12888888 ns')==3 and 'vsyncRate=144.00 Hz' in sf,sf
 print(sf.splitlines()[0])
def apply(ns):
 assert root('service call SurfaceFlinger 1047 i64 %d i64 %d i64 12888888'%(ns,ns))=='Result: Parcel(NULL)'
 check_time(ns)
def record(hz):
 n=sys.argv[1]+'-'+str(hz)
 check_time(ns)
 check("deviceLocked=1" in sh("dumpsys trust"),'stop for unlocked test')
 with open(n+'.pftrace','xb') as f:
  p=sp.Popen(adb+['shell','-T','set -o pipefail; echo '+base64.b64encode(cfg.encode()).decode()+' | base64 -d | perfetto --txt -c - --notify-fd 2 -o -'],stdout=f,stderr=sp.PIPE)
  err=bytearray()
  while True:
   c=p.stderr.read(1)
   if c==b'\0':break
   check(c,err)
   err.extend(c)
  try:
   for i in range(3):
    for op,state in [('expand-settings','true'),('collapse','false')]:
     t=sh('cat /proc/uptime && cmd statusbar '+op).split()[0]
     check('</hierarchy>' in sh('uiautomator dump /proc/self/fd/1 | cat'),'idle')
     st=sh('dumpsys activity service com.android.systemui/.SystemUIService | grep isShadeOrQsExpanded')
     log(n+'.jsonl',[op,i,t,st])
     check(st.endswith('='+state),st)
     check(p.poll() is None,'trace too short')
  finally:
   check(p.wait(timeout=17)==0,p.stderr.read())
 print(hz,sh('cmd display get-active-mode 0'),flush=True)

check_time(8500000)
check('deviceLocked=1' in sh('dumpsys trust'),'must be locked')
try:
 sh('input keyevent KEYCODE_WAKEUP')
 check('</hierarchy>' in sh('uiautomator dump /proc/self/fd/1 | cat'),'idle')
 try:
  for tag,ns in [('q85a',8500000),('q95',9500000),('q85b',8500000)]:
   sys.argv[1:]=[tag]
   if tag!='q85a':apply(ns)
   record('144')
 finally:
  apply(8500000)
finally:
 sh('input keyevent KEYCODE_SLEEP')
