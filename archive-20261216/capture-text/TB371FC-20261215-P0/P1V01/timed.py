import sys,subprocess as sp,hashlib,shlex,re
from pathlib import Path
adb=['D:/TB371FC/platform-tools/adb.exe','-s','TB371FC-UNIT-A']
def root(cmd):
 return sp.check_output(adb+['shell','-T','su 0 sh -c '+shlex.quote('set -eu; '+cmd)],timeout=15,text=True).strip()
media=Path('D:/capture/TB371FC-20261212-POWER-01/m4-venus/clips')
def test(path,fps,n,reps):
 dest=Path(sys.argv[1]+'-'+path.stem+'.log')
 print(dest,flush=True)
 for p in [Path('timed.jar'),path]:
  sp.run(adb+['push',str(p),tmp+'/'],check=True,timeout=35)
  assert root('sha256sum '+tmp+'/'+p.name).split()[0]==hashlib.sha256(p.read_bytes()).hexdigest()
 root('chmod 0444 '+tmp+'/timed.jar')
 cmd=f'cd {tmp} && CLASSPATH={tmp}/timed.jar app_process /system/bin TimedDecode {path.name} {fps} {n} {reps}'
 with dest.open('xb') as f:
  r=sp.run(adb+['shell','-T','su 0 sh -c '+shlex.quote(cmd)],stdout=f,stderr=sp.STDOUT,timeout=170)
 out=dest.read_text()
 print(out.splitlines()[:2],out.splitlines()[-1:],flush=True)
 root(f'cd {tmp} && rm timed.jar {path.name}')
 r.check_returncode()
 assert f'PASS frames={n*reps} eos=true' in out
assert root('getprop sys.boot_completed')=='1'
tmp=root('mktemp -d /dev/p1venus.XXXXXXXX')
assert re.fullmatch(r'/dev/p1venus\.[a-zA-Z0-9]{8}',tmp)
print(tmp,flush=True)
root('chown shell:shell '+tmp)
if sys.argv[2]=='short':
 for f in ['1920x1080-h264-36','1920x1080-hevc-36','3840x2160-h264-36','3840x2160-hevc-36']:
  test(media/(f+'.mp4'),30,36,1)
 test(Path('u60.mp4'),60,120,1)
 test(Path('u120.mp4'),120,240,1)
else:
 for rate in map(int,sys.argv[2:]):
  if rate==30:test(media/'seek.mp4',30,240,8)
  else:test(Path('u'+str(rate)+'.mp4'),rate,rate*2,30)
root('rmdir '+tmp)
