import subprocess as sp,json
from pathlib import Path
adb=['D:/TB371FC/platform-tools/adb.exe','-s','TB371FC-UNIT-A','shell','-T']
def output(cmd):
 return sp.check_output(adb+[cmd],timeout=15).decode().strip()
assert output('getprop sys.boot_completed')=='1'
assert output('getprop ro.opengles.version')=='196610'
features=output('pm list features')
matches=[s for s in features.splitlines() if 'vulkan' in s.lower() or 'gles' in s.lower()]
print(*matches,sep='\n')
assert 'feature:reqGlEsVersion=0x30002' in matches
for name,level in [('version',4206592),('level',1),('compute',0)]:
 for v,want in [(level,True),(level+1,False)]:
  r=sp.run(adb+['pm','has-feature','android.hardware.vulkan.'+name,str(v)],capture_output=True,text=True,timeout=8)
  print(name,v,r.stdout.strip(),r.returncode)
  assert r.returncode==int(not want) and r.stdout.strip()==str(want).lower()
for cmd,path in [('cmd gpu vkjson','after.json'),('cmd gpu vkprofiles','profiles.json')]:
 s=output(cmd)
 json.loads(s)
 Path(path).write_text(s)
print('PASS')
