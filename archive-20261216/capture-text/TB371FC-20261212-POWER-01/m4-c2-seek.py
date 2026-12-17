from gate2 import run,root
import hashlib,sys
vl=root/'m4-venus'
d='/dev/c201/'
for p in [vl/'clips/seek.mp4',vl/'seek.jar']:
    print(run('push',str(p),d,timeout=25))
    if run('shell','sha256sum '+d+p.name).split()[0]!=hashlib.sha256(p.read_bytes()).hexdigest():raise ValueError(p)
run('shell','chmod 0444 '+d+'seek.jar')
import subprocess
from gate2 import adb,sn
out=vl/sys.argv[1]
with out.open('xb') as f:
    subprocess.run([adb,'-s',sn,'shell','cd /dev/c201 && CLASSPATH=/dev/c201/seek.jar app_process /system/bin VenusSeek /dev/c201/seek.mp4'],stdout=f,stderr=subprocess.STDOUT,check=True,timeout=200)
lines=out.read_text().splitlines()
assert lines[-1]=='PASS Surface 240 seek 120 reopen 240' and sum(r.startswith('IMAGE ') for r in lines)==600
print([l for l in lines if not l.startswith('IMAGE ')])
run('shell','cd /dev/c201 && rm seek.mp4 seek.jar')
