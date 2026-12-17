import sys,subprocess as sp,hashlib,shlex,re
from pathlib import Path
adb=['D:/TB371FC/platform-tools/adb.exe','-s','TB371FC-UNIT-A']
def root(cmd):
 return sp.check_output(adb+['shell','-T','su 0 sh -c '+shlex.quote('set -eu; '+cmd)],timeout=15,text=True).strip()
media=Path('D:/capture/TB371FC-20261212-POWER-01/m4-venus/clips')
tmp=root('mktemp -d /dev/p1venus.XXXXXXXX')
assert re.fullmatch(r'/dev/p1venus\.[a-zA-Z0-9]{8}',tmp)
print(tmp,flush=True)
root('chown shell:shell '+tmp)

files=[Path('resize.jar'),media/'1920x1080-hevc-36.mp4',media/'3840x2160-hevc-36.mp4']
for p in files:
 sp.run(adb+['push',str(p),tmp+'/'],check=True,timeout=30)
 assert root('sha256sum '+tmp+'/'+p.name).split()[0]==hashlib.sha256(p.read_bytes()).hexdigest()
root('chmod 0444 '+tmp+'/resize.jar')
out=root(f'cd {tmp} && CLASSPATH={tmp}/resize.jar app_process /system/bin Resize '+' '.join(f.name for f in files[1:]))
Path(sys.argv[1]+'.log').write_text(out)
print(out)
root('cd '+tmp+' && rm '+' '.join(f.name for f in files)+' && rmdir '+tmp)
