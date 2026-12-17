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
push('soc.jar')
try:
 print(shell(f'cd {tmp} && chmod 0444 soc.jar && CLASSPATH={tmp}/soc.jar app_process /system/bin ReadSoc'))
finally:
 shell(f'rm {tmp}/soc.jar && rmdir {tmp}')
