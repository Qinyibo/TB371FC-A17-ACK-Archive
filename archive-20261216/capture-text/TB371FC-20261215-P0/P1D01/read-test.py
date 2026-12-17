from pathlib import Path
import subprocess as sp, shlex, hashlib, re, sys
adb=['D:/TB371FC/platform-tools/adb.exe','-s','TB371FC-UNIT-A']
def shell(cmd):
 return sp.check_output(adb+['shell','-T','su 0 sh -c '+shlex.quote('set -eu; '+cmd)],text=True,timeout=25).strip()
tmp=shell("mktemp -d /dev/display.XXXXXXXX")
assert re.fullmatch('/dev/display[.][a-zA-Z0-9]{8}',tmp)
print(tmp,flush=True)
shell('chown shell:shell '+tmp)
def push(name):
 sp.run(adb+['push',name,tmp+'/'],check=True)
 assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==shell('sha256sum '+tmp+'/'+name).split()[0]
push('ufs')
try:
 print(shell(f'cd {tmp} && chmod 0700 ufs && ls /sys/block/dm-2/slaves && cat /sys/block/sda/stat'))
 for n in (1,4,4,1):
  print(shell(f"""cd /sys/devices/platform/soc@0/1d84000.ufshc
{tmp}/ufs {n} & job=$!
while test -d /proc/$job; do
 cat power_info/gear power_info/lane power_info/rate power_info/link_state devfreq/*/cur_freq wb_on | tr '\\n' ' '
 echo
done | sort | uniq -c
wait "$job"
cat /sys/block/sda/stat"""),flush=True)
finally:
 shell(f'rm {tmp}/ufs && rmdir {tmp}')
