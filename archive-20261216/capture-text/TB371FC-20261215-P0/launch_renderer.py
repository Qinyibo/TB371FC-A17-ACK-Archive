import subprocess as sp, shlex, re, sys
adb=['D:/TB371FC/platform-tools/adb.exe','-s','TB371FC-UNIT-A','shell']
def sh(cmd):return sp.check_output(adb+[cmd],timeout=22,stderr=sp.STDOUT).decode(errors='replace').replace('\r','').strip()
def setprop(value):
 sh("su 0 setprop debug.hwui.renderer "+shlex.quote(value))
 if sh('getprop debug.hwui.renderer')!=value: raise RuntimeError('renderer property')
if sh('getprop debug.hwui.renderer')!='':raise RuntimeError('renderer not default')
if 'deviceLocked=0' not in sh('dumpsys trust'):raise RuntimeError('locked')
if sys.argv[1] not in ['default','skiavk']:raise RuntimeError('mode')
try:
 if sys.argv[1]=='skiavk':setprop('skiavk')
 launch=sh('am start -W -S -a android.intent.action.MAIN -c android.intent.category.HOME -n com.android.launcher3/.uioverrides.QuickstepLauncher')
 if 'Status: ok' not in launch:raise RuntimeError(launch[:286])
 print(launch[:215],flush=True)
 print(sh('dumpsys gfxinfo com.android.launcher3 | grep "Pipeline=" | head -n 1'))
finally:
 if sys.argv[1]=='skiavk':setprop('')
print(sh('dumpsys window displays | grep mCurrentFocus; getprop debug.hwui.renderer'))
print(*[x[:135] for x in sh('dumpsys SurfaceFlinger').splitlines() if re.search(r'\|\s*(CLIENT|DEVICE)\s*\|',x)][:6],sep='\n')
