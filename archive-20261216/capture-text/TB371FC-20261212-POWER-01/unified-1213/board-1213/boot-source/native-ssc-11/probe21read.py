from pathlib import Path
import sys,hashlib,subprocess,re
sys.path.insert(0,str(Path(__file__).resolve().parents[4]))
from gate2 import run,adb,sn
def sh(c,timeout=15):
    return run('shell','-T',c,timeout=timeout)
pid=sh("pidof cpustatsd")
assert pid.isdigit() and sh("readlink /proc/"+pid+"/exe")=="/system/bin/cpustatsd"
assert sh("cat /sys/devices/system/cpu/online")=="0-7" and sh("id -u")=="0"
boot=sh("cat /proc/sys/kernel/random/boot_id")
folder=sh("mktemp -d /dev/cpu-stats.XXXXXXXX")
assert re.fullmatch(r"/dev/cpu-stats\.[0-9A-Za-z]{8}",folder)
remote=folder+"/read"
subprocess.run([adb,'-s',sn,'push','cpu21read',remote],check=True,timeout=10)
try:
    assert sh("sha256sum "+remote).split()[0]==hashlib.sha256(Path('cpu21read').read_bytes()).hexdigest()
    result=sh("chmod 700 "+remote+" && "+remote+" "+pid,75)
    assert sh("pidof cpustatsd")==pid and sh("cat /proc/sys/kernel/random/boot_id")==boot
    print(result)
    Path('cpustats-'+boot+'.txt').write_text(result+'\n')
finally:
    sh("rm "+remote+" && rmdir "+folder)
