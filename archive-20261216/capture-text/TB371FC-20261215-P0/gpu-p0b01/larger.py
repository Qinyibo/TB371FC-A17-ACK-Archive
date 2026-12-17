from pathlib import Path
import sys,subprocess as sp,shlex
def root(s):
 return sp.check_output(['D:/TB371FC/platform-tools/adb.exe','-s','TB371FC-UNIT-A','shell','su 0 sh -c '+shlex.quote('set -eu; '+s)],timeout=8).decode().replace('\r','').strip()
def stats():
 print(root("cat "+path+"; grep -E 'ShmemHugePages|MemAvailable' /proc/meminfo; grep -E '^thp_file_alloc |^thp_file_fallback |^compact_stall |^allocstall_normal ' /proc/vmstat; cat /sys/class/power_supply/mm8013/{capacity,temp}"),flush=True)
path='/sys/kernel/mm/transparent_hugepage/shmem_enabled'
if '[never]' not in root('cat '+path):raise ValueError('prior setting unknown')
stats()
try:
 root('echo within_size > '+path)
 if '[within_size]' not in root('cat '+path):raise ValueError('ineffective')
 sp.run([sys.executable,'-u','vm-time.py','larger-'],check=True)
 stats()
 for name,scene in [('wait-r2','recents'),('wait-s2','switch')]:
  sp.run([sys.executable,'-u','gpu-p0b01/probe.py',name,scene],cwd='..',check=True)
  stats()
finally:
 root('echo never > '+path)
 if '[never]' not in root('cat '+path):raise ValueError('restore')
 print('RESTORED',flush=True)
 stats()
