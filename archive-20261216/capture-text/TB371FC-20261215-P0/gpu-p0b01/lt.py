import subprocess as sp,shlex,sys,re
from pathlib import Path
def sh(cmd):
 return sp.check_output(['D:/TB371FC/platform-tools/adb.exe','-s','TB371FC-UNIT-A','shell',cmd],timeout=16,stderr=sp.STDOUT).decode(errors='replace').replace('\r','').strip()
def root(s):return sh('su 0 sh -c '+shlex.quote('set -eu; '+s))
def change(k,v):
 root('setprop '+k+' '+shlex.quote(v))
 if sh('getprop '+k)!=v:raise RuntimeError(k)
keys=('debug.mesa.tu.autotune.algo','debug.mesa.tu.debug')
mode=sys.argv[1]
if mode not in ('prefer_gmem','prefer_sysmem','profiled','bandwidth','reset'): raise ValueError(mode)
for k in keys:
 if sh('getprop '+k): raise RuntimeError(k+' not clear')
if 'deviceLocked=0' not in sh('dumpsys trust'):raise RuntimeError('locked')
def launch():
 before=sh('pidof com.android.launcher3')
 launch=sh('am start -W -S -a android.intent.action.MAIN -c android.intent.category.HOME -n com.android.launcher3/.uioverrides.QuickstepLauncher')
 if 'Status: ok' not in launch:raise RuntimeError(launch[:190])
 if 'com.android.launcher3' not in sh('uiautomator dump /proc/self/fd/1 | cat'):raise RuntimeError('not ready')
 pid=sh('pidof com.android.launcher3')
 if not pid.isdigit() or pid==before:raise RuntimeError('No process change')
 if 'Pipeline=Skia (Vulkan)' not in sh('dumpsys gfxinfo com.android.launcher3'):raise RuntimeError('non-Vulkan')
 print('Launcher pid',pid)
 return pid
try:
 if mode!='reset':
  change(keys[0],mode)
  change(keys[1],'startup')
 pid=launch()
finally:
 for k in keys:change(k,'')
print('props restored')
if mode!='reset':
 lines=[x for x in sh('logcat -d --pid '+pid).splitlines() if 'TU_AUTOTUNE' in x or 'TU_DEBUG=' in x]
 print(lines[:3])
 if not any('('+mode+')' in x for x in lines):raise RuntimeError('not confirmed')
