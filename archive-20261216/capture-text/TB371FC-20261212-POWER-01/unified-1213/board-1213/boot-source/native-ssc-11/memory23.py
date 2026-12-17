from pathlib import Path
import subprocess as sp,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[4]))
from gate2 import run,adb,sn
boot=run('shell','cat /proc/sys/kernel/random/boot_id')
assert run("shell","getprop sys.boot_completed;id -u").split()==["1","0"]
dst=Path("memory23-"+boot)
dst.mkdir()
for n,path in [('live.dtb','/sys/firmware/fdt'),('iomem','/proc/iomem'),('meminfo','/proc/meminfo'),('zones','/proc/zoneinfo')]:
    data=sp.check_output([adb,'-s',sn,'exec-out','cat '+path],timeout=15)
    assert data
    if n=='live.dtb':assert data[:4]==b'\xd0\x0d\xfe\xed'
    (dst/n).write_bytes(data)
assert boot==run('shell','cat /proc/sys/kernel/random/boot_id')
print(dst)
