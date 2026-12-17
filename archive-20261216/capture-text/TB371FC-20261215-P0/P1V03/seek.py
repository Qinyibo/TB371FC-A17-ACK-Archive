from pathlib import Path
import subprocess as sp, shlex, hashlib, re, sys
adb=['D:/TB371FC/platform-tools/adb.exe','-s','TB371FC-UNIT-A']
def shell(cmd):
 return sp.check_output(adb+['shell','-T','su 0 sh -c '+shlex.quote('set -eu; '+cmd)],text=True,timeout=25).strip()
tmp=shell("mktemp -d /dev/venus.XXXXXXXX")
assert re.fullmatch('/dev/venus[.][a-zA-Z0-9]{8}',tmp)
print(tmp,flush=True)
shell('chown shell:shell '+tmp)
def push(name):
 sp.run(adb+['push',name,tmp+'/'],check=True)
 assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==shell('sha256sum '+tmp+'/'+name).split()[0]
def verify(log,ref):
 expected=[s.split()[-1] for s in Path(ref).read_text().splitlines() if not s.startswith('#')]
 assert len(expected)==120
 pix=[s.split() for s in log.splitlines() if s.startswith("PIX ")]
 targets=[0,82,34,93,11,77,36,88,1,115]
 assert [(int(t),int(i)) for _,t,i,_ in pix]==[(t,i) for t,x in enumerate(targets) for i in range(x,x+5)]
 for _,trial,i,sha in pix:
  if sha!=expected[int(i)]:raise ValueError((trial,i,sha,expected[int(i)]))
 assert log.strip().endswith("PASS EOS")
push('seek.jar')
shell('chmod 0444 '+tmp+'/seek.jar')
try:
 for codec in sys.argv[2:]:
  file=codec+'.mp4'
  push(file)
  cmd=f'cd {tmp} && CLASSPATH={tmp}/seek.jar app_process /system/bin SeekIntegrity {file}'
  r=sp.run(adb+['shell','-T','su 0 sh -c '+shlex.quote(cmd)],timeout=100,capture_output=True,text=True)
  Path(sys.argv[1]+'-'+codec+'.log').write_text(r.stdout+r.stderr)
  print(codec,r.stdout[:70],r.stdout[-125:],r.stderr[-200:],flush=True)
  shell('rm '+tmp+'/'+file)
  r.check_returncode()
  verify(r.stdout,codec+'.hash')
  print(codec,'50/50 match',flush=True)
finally:
 shell(f'rm {tmp}/seek.jar && rmdir {tmp}')
