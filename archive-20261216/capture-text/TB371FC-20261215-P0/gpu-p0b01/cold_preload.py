import subprocess as sp, sys, shlex
from pathlib import Path
def sh(cmd):
 return sp.check_output(['D:/TB371FC/platform-tools/adb.exe','-s','TB371FC-UNIT-A','shell','su 0 sh -c '+shlex.quote('set -eu; '+cmd)],timeout=12).decode().replace('\r','').strip()
def check(ns):
 sf=sh("dumpsys SurfaceFlinger | grep -E 'activeMode=|SF duration:'")
 assert sf.count('SF duration:   %d ns'%ns)==3 and sf.count('app duration:  12888888 ns')==3 and 'vsyncRate=144.00 Hz' in sf,sf
 print(sf.splitlines()[0])
identifier="com.android.shell:TB371FCP04Preload"
def readflag(val):
 key=sh('cmd overlay lookup com.android.launcher3 com.android.launcher3:bool/config_enableTaskSnapshotPreloading')
 print("preload",key)
 if key!=val:raise RuntimeError(key)
def run(name,val):
 check(8500000)
 readflag(val)
 sp.run([sys.executable,'-u','gpu-p0b01/lt.py','reset'],check=True,timeout=35)
 pid=sh('pidof com.android.launcher3')
 for tag in [name]:
  sp.run([sys.executable,'-u','gpu-p0b01/cold_probe.py',tag,'recents'],check=True,timeout=70)
  assert sh('pidof com.android.launcher3')==pid
  readflag(val)
  logs=sh('logcat -d --pid='+pid+' -s PreloadThumbnailUseCase:D')
  print(tag,'preload events',logs.count('Preloading thumbnails'))
 check(8500000)
assert 'deviceLocked=0' in sh("dumpsys trust | grep -o 'deviceLocked=.' | head -n 1")
readflag("true")
assert '[ ] '+identifier in sh('cmd overlay list com.android.launcher3')
try:
 run('cold04a','true')
 try:
  sh('cmd overlay enable --user 0 '+identifier)
  run('cold04b','false')
 finally:
  sh('cmd overlay disable --user 0 '+identifier)
  readflag('true')
  assert '[ ] '+identifier in sh('cmd overlay list com.android.launcher3')
 run('cold04c','true')
finally:
 sh('input keyevent KEYCODE_SLEEP')
