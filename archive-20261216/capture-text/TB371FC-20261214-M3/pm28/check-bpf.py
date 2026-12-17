"""Read-only A17 RC9 loader check. Check presence, never infer live event flow from a pin."""
import re
from pathlib import Path, PurePosixPath
import subprocess
import sys

def shell(cmd):
    return subprocess.check_output([sys.argv[1],'-s','TB371FC-UNIT-A','shell','-T',cmd],
                                   timeout=15,text=True).strip()
here=Path(__file__).resolve().parent
def failures(text):
    return set(re.findall(r'BpfLoader-rs: Error when loading /system/etc/bpf/([^:]+):',text))
wanted=failures((here/'ufs-early-errors.log').read_text())
table={}
for line in (here/'bpf.tsv').read_text().splitlines():
    name,h,*pins=line.split('\t')
    if any(not re.fullmatch('[A-Za-z0-9_./]+',p) or '..' in p or p.startswith('/') for p in [name]+pins):
        raise ValueError(name)
    if name in table or not pins:raise ValueError(name)
    table[name]=(h,pins)
if set(table)!=wanted or len(table)!=10:raise ValueError('historical set mismatch')
if shell('getprop ro.serialno')!='TB371FC-UNIT-A' or shell('getprop sys.boot_completed')!='1':
    raise SystemExit('wrong device or incomplete boot')
session=shell('cat /proc/sys/kernel/random/boot_id')
print('boot',session)
sums=shell('cd /system/etc/bpf && sha256sum '+' '.join(table)).splitlines()
actual={name:sha for sha,name in (s.split() for s in sums)}
if actual!={k:v[0] for k,v in table.items()}:raise ValueError('system BPF inventory drift')
logs=shell('dmesg | grep "BpfLoader-rs:"')
print('observed loader errors:')
for ln in logs.splitlines():
    if 'Error when loading' in ln:print(ln)
dirs=sorted({str(PurePosixPath(p).parent) for _,pins in table.values() for p in pins})
published=set()
for d in dirs:
    for node in shell('ls -1 /sys/fs/bpf/'+d).splitlines():
        published.add(str(PurePosixPath(d)/node))
bad=failures(logs)
ok=0
missing=[]
for item,(_,pins) in table.items():
    absent=set(pins)-published
    missing.extend(absent)
    ok+=int(not absent and item not in bad)
    print(item,'missing '+','.join(sorted(absent)) if absent else 'all program nodes present',len(pins))
count=sum(len(x[1]) for x in table.values())
print('hash match',len(table),'objects with all pins and no load error',ok,'/',len(table),'pinned',count-len(missing),'/',count)
if session!=shell('cat /proc/sys/kernel/random/boot_id'):raise SystemExit('boot changed')
if bad or missing:raise SystemExit(1)
