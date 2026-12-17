from gate2 import root,run
from pathlib import Path
import re,csv,shlex
d=root/'music02/thermal01-services'
identity=(d/'identity.txt').read_text().splitlines()[0]
def get(c):return run('shell','set -eu;set -o pipefail;'+c,timeout=25)
assert get('cat /proc/sys/kernel/random/boot_id')==identity
rows=list(csv.DictReader((d/'services.tsv').open(),delimiter='\t'))
proc=get('logcat -d -b all -t 18000 -v monotonic -s init:I')
dirs=get('grep "^dir[.]" /linkerconfig/ld.config.txt')
ns=[m.groups() for m in re.finditer(r"^dir\.(\w+) = (.+)$",dirs,re.M)]
rc=get('grep -HnE "^[[:space:]]*service[[:space:]]+" /vendor/etc/init/*.rc /vendor/etc/init/hw/*.rc /postinstall/etc/init/*.rc /system/etc/init/*.rc /system/etc/init/hw/*.rc /system_ext/etc/init/*.rc')
res=[]
for row in rows:
    n=row['service']
    p=shlex.quote(row['program'])
    elf=get(f'readlink -f {p};od -An -tx1 -N5 {p}')
    real,head=elf.splitlines()
    bits={'7f 45 4c 46 01':'32','7f 45 4c 46 02':'64'}[head.strip()]
    section=next(a for a,b in ns if real.startswith(b))
    statuses=[s.split("Service '",1)[-1] for s in proc.splitlines() if "Service '"+n+"'" in s and ('exited' in s or 'killed' in s)]
    entries=[s.split(':',2)[0] for s in rc.splitlines() if re.search(r':\s*service\s+'+re.escape(n)+r'\s',s)]
    res.append([n,bits,section,'|'.join(entries),str(len(statuses)),statuses[-1] if statuses else 'not observed',row['linker']])
assert get('cat /proc/sys/kernel/random/boot_id')==identity
with (d/'abi.tsv').open('x',encoding='utf8') as f:
    f.write("service\tELF\tsection\tinit\texits\tlast\tlinker\n")
    for line in res:
        f.write('\t'.join(line)+'\n')
        print(*line[:3],line[4],line[5][-14:],len(line[3].split('|')))
