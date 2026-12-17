import subprocess as sp, sys, shlex
from pathlib import Path
adb=['D:/TB371FC/platform-tools/adb.exe','-s','TB371FC-UNIT-A']
def sh(cmd):
 return sp.check_output(adb+['shell','su 0 sh -c '+shlex.quote('set -eu; '+cmd)],timeout=12).decode().replace('\r','').strip()
pid=sh('pidof com.android.launcher3')
assert pid.isdigit()
tid=sh("ps -AT -o PID,TID,CMD | awk '$1 == "+pid+" && $3 == \"RenderThread\" {print $2}'")
assert tid.isdigit()
def check():
 assert sh('cat /proc/'+pid+'/task/'+tid+'/comm')=='RenderThread'
def mask():
 check()
 return sh('taskset -p '+tid).split()[-1]
before=mask()
print('initial',pid,tid,before)
assert before=='ff'
def switch_mask(m):
 check()
 print(sh('taskset -p '+m+' '+tid))
 assert mask()==m
def probe(tag,mode,expected):
 assert mask()==expected
 assert not Path(tag+'.jsonl').exists() and not Path(tag+'.pftrace').exists()
 sp.run([sys.executable,'-u','gpu-p0b01/probe.py',tag,mode],check=True,timeout=65)
 assert mask()==expected
try:
 try:
  switch_mask('f0')
  probe('rt4r','recents','f0')
  probe('rt4s','switch','f0')
 finally:
  switch_mask(before)
 probe('rt0r','recents',before)
 probe('rt0s','switch',before)
finally:
 sh('input keyevent KEYCODE_SLEEP')
 print('end',mask())
