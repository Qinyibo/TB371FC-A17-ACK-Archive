from p01device import sh,check,adb,sp,Path,time,log,root
import sys,base64
cfg="""buffers { size_kb: 32768 fill_policy: DISCARD }
duration_ms: 15500
data_sources { config { name: "android.surfaceflinger.frametimeline" } }
data_sources { config { name: "linux.ftrace" ftrace_config { ftrace_events: "drm/drm_vblank_event" atrace_categories: "gfx" atrace_categories: "view" } } }
"""
def mode(hz,ns):
 if sys.argv[1]=='boot':
  sf=sh('dumpsys SurfaceFlinger')
  check('renderRate=144.00 Hz' in sf and 'vsyncRate=144.00 Hz' in next(l for l in sf.splitlines() if 'activeMode=' in l) and sf.count('8500000 ns')==3,'boot')
  return sf
 default=hz=='default'
 if default:
  sh('settings delete system min_refresh_rate && settings delete system peak_refresh_rate')
 else:
  sh(f'settings put system peak_refresh_rate {hz}.0 && settings put system min_refresh_rate {hz}.0')
 target=144 if default else hz
 fps=48 if default else hz
 end=time.monotonic()+5
 while time.monotonic()<end:
  sf=sh('dumpsys SurfaceFlinger')
  if f'vsyncRate={target}.00 Hz' in next(l for l in sf.splitlines() if 'activeMode=' in l) and f'renderRate={fps}.00 Hz' in sf:break
 else:raise RuntimeError(sh('cmd display get-active-mode 0'))
 if not default:check(root(f'service call SurfaceFlinger 1047 i64 {ns} i64 {ns} i64 12888888')=='Result: Parcel(NULL)','1047')
 sf=sh('dumpsys SurfaceFlinger')
 check(sf.count(f'SF duration:   {ns} ns')==3,'duration')
 return sf
def record(hz):
 n=sys.argv[1]+'-'+str(hz)
 sf=mode(hz,sys.argv[2])
 Path(n+'.sf').write_text(sf,encoding='utf8')
 Path(n+'.disp').write_text(sh('dumpsys display'),encoding='utf8')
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
try:
 for hz in sys.argv[3:]:record(hz)
finally:
 mode(144,8500000)

