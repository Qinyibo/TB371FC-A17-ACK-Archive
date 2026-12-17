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
check(8500000)
assert 'deviceLocked=0' in sh("dumpsys trust | grep -o 'deviceLocked=.' | head -n 1")
try:
 try:
  apply(9500000)
  probe('win95s','switch',9500000)
  probe('win95r','recents',9500000)
 finally:
  apply(8500000)
 probe('win85s','switch',8500000)
finally:
 sh('input keyevent KEYCODE_SLEEP')
