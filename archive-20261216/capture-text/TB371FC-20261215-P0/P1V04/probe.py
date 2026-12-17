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
 assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==shell('sha256sum '+tmp+'/'+Path(name).name).split()[0]
push('hdr.jar')
push('../P1V03/hdr.mp4')
shell(f'chmod 0444 {tmp}/hdr.jar')
mode=sys.argv[1]
assert mode in ('buffer','surface')
try:
 cmd=f'cd {tmp} && CLASSPATH={tmp}/hdr.jar app_process /system/bin CheckHdr hdr.mp4 {mode}'
 r=sp.run(adb+['shell','-T','su 0 sh -c '+shlex.quote(cmd)],capture_output=True,text=True,timeout=32)
 Path(sys.argv[2]+'-'+mode+'.txt').write_text(r.stdout+r.stderr)
 print(r.stdout[:1300],r.stderr[-400:])
 r.check_returncode()
 ref=[l.split()[-1] for l in Path('../P1V03/hdr.hash').read_text().splitlines() if not l.startswith('#')]
 out=[l.split()[-1] for l in r.stdout.splitlines() if l.startswith('HASH ')]
 print(len(out),'frames',sum(x==y for x,y in zip(out,ref)),'matches',flush=True)
 assert len(out)==30 and ref==out
finally:
 shell(f'rm {tmp}/hdr.jar {tmp}/hdr.mp4 && rmdir {tmp}')
