from p0device import *
name,method=sys.argv[1:]
check(method in ('fp','dwarf'),'method')
def act(cmd):
 out=sh("cat /proc/uptime; "+cmd+"; cat /proc/uptime")
 return [float(l.split()[0]) for l in out.splitlines() if re.fullmatch(r'[\d.]+ [\d.]+',l)]
try:
 check('deviceLocked=0' in sh('dumpsys trust') and not sh('getprop vendor.minigbm.debug'),'start')
 check(sh('pidof surfaceflinger')=='15810','pid')
 perf='/data/local/tmp/'+name+'.perf'
 sh('test ! -e '+perf)
 cfg=base64.b64encode(Path('r2diag.pb').read_bytes()).decode()
 with open(name+'.b64','xb') as out:
  proc=sp.Popen(adb+['shell','-T','set -o pipefail; echo '+cfg+' | base64 -d | perfetto -c - --notify-fd 2 -o - | base64'],stdout=out,stderr=sp.PIPE)
  line=bytearray()
  while len(line)<4096:
   c=proc.stderr.read(1)
   if c==b'\0':break
   if not c:raise ValueError(line)
   line.extend(c)
  else:raise ValueError(line)
  rec=sp.Popen(adb+['shell','-T',f'su 0 simpleperf record -p 15810 -e cpu-clock -f 299 --clockid boottime --start_profiling_fd 1 --duration 20 --call-graph {method} -o '+perf],stdout=sp.PIPE,stderr=sp.PIPE)
  ok=rec.stdout.read(7)
  if ok!=b'STARTED':raise ValueError((ok,rec.stderr.read()))
  for i in range(1,4):
   for g,x in [('backhome','920 2930 920 1160 240'),('switch','350 2920 1510 2920 260')]:
    if g=='switch':sh('am start -W -n org.lineageos.jelly.dev/org.lineageos.jelly.MainActivity')
    sh('am start -W -a android.settings.SETTINGS')
    check('com.android.settings' in sh('dumpsys window displays | grep mCurrentFocus'),'settings')
    t,e=act('input swipe '+x)
    screen=sh('uiautomator dump /proc/self/fd/1 | cat')
    check(('com.android.launcher3' if g=='backhome' else 'org.lineageos.jelly.dev') in screen,g)
    log(name+'.jsonl',[g,i,t,e,hashlib.sha256(screen.encode()).hexdigest()[:12]])
    print(g,i,t,e,flush=True)
finally:
 try:sh('input keyevent KEYCODE_HOME')
 finally:sh('input keyevent KEYCODE_SLEEP')
check(rec.wait(timeout=20)==0,rec.stderr.read())
print(proc.wait(timeout=25),proc.stderr.read()[-200:])
check(proc.returncode==0,'trace')
with open(name+'.b64','rb') as src,open(name+'.pftrace','xb') as dst:base64.decode(src,dst)
sp.run(adb+['pull',perf,name+'.perf'],check=True)
check(hashlib.sha256(Path(name+'.perf').read_bytes()).hexdigest()==root('sha256sum '+perf).split()[0],'hash')
root('rm '+perf)
