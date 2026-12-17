import subprocess as sp,sys
adb=['D:/TB371FC/platform-tools/adb.exe','-s','TB371FC-UNIT-A','shell']
def event(key):
 sp.run(adb+['input','keyevent',key],check=True,timeout=6)
try:
 event("KEYCODE_WAKEUP")
 sp.run([sys.executable,'-u','paired.py',sys.argv[1]+'-lit','13','5'],check=True,timeout=78)
finally:
 event("KEYCODE_SLEEP")
sp.run([sys.executable,'-u','paired.py',sys.argv[1]+'-off','9','5'],check=True,timeout=58)
