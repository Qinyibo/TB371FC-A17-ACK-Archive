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
w,h,n,tag=sys.argv[1:]
dest=Path(tag+'.mp4')
assert not dest.exists() and w.isdigit() and h.isdigit() and n.isdigit()
push("encode.jar")
rootcmd=f'cd {tmp} && chmod 0444 encode.jar && CLASSPATH={tmp}/encode.jar app_process /system/bin EncodeBars {w} {h} {n} out.mp4'
try:
 r=sp.run(adb+['shell','-T','su 0 sh -c '+shlex.quote(rootcmd)],capture_output=True,text=True,timeout=55)
 Path(tag+'.log').write_text(r.stdout+r.stderr)
 print((r.stdout+r.stderr)[-630:])
 r.check_returncode()
 assert 'EOS '+n+' frames' in r.stdout
 with dest.open('xb') as out:
  sp.run(adb+['exec-out','su 0 cat '+tmp+'/out.mp4'],stdout=out,check=True)
 assert shell('sha256sum '+tmp+'/out.mp4').split()[0]==hashlib.sha256(dest.read_bytes()).hexdigest()
finally:
 shell(f'cd {tmp} && rm encode.jar && if [ -f out.mp4 ]; then rm out.mp4; fi && rmdir {tmp}')
