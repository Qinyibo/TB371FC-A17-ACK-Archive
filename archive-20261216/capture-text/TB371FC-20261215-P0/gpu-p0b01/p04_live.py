import subprocess as sp, sys, shlex
from pathlib import Path
def sh(cmd):
 return sp.check_output(['D:/TB371FC/platform-tools/adb.exe','-s','TB371FC-UNIT-A','shell','su 0 sh -c '+shlex.quote('set -eu; '+cmd)],timeout=12).decode().replace('\r','').strip()
def check(ns):
 sf=sh("dumpsys SurfaceFlinger | grep -E 'activeMode=|SF duration:'")
 assert sf.count('SF duration:   %d ns'%ns)==3 and sf.count('app duration:  12888888 ns')==3 and 'vsyncRate=144.00 Hz' in sf,sf
 print(sf.splitlines()[0])
def apply(ns):
 assert sh('service call SurfaceFlinger 1047 i64 %d i64 %d i64 12888888'%(ns,ns))=='Result: Parcel(NULL)'
 check(ns)
def probe(tag,mode,ns):
 check(ns)
 assert not Path(tag+'.jsonl').exists() and not Path(tag+'.pftrace').exists()
 sp.run([sys.executable,'-u','gpu-p0b01/probe.py',tag,mode],check=True,timeout=65)
 check(ns)
def trial(prefix,ns,order):
 for t in order:
  if t=="d":
   check(ns)
   sp.run([sys.executable,'-u','sf_draw_test.py',prefix+t,'page','a',str(ns)],check=True,timeout=85)
   check(ns)
  else:
   probe(prefix+t,{'r':'recents','s':'switch'}[t],ns)
assert 'deviceLocked=0' in sh("dumpsys trust | grep -o 'deviceLocked=.' | head -n 1")
assert sh('cmd overlay lookup com.android.launcher3 com.android.launcher3:bool/config_enableTaskSnapshotPreloading')=='false'
try:
 sp.run([sys.executable,'-u','gpu-p0b01/cold_probe.py','p04fresh','recents'],check=True,timeout=70)
 trial("p04live",8500000,"rs")
 probe("p04warm","recents",8500000)
finally:
 sh('input keyevent KEYCODE_SLEEP')
