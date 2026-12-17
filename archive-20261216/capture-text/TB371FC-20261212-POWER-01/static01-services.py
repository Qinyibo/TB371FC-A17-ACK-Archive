from gate2 import run,root
from pathlib import PurePosixPath
import csv,re
d=root/'music02/static01-services'
boot=(d/'identity.txt').read_text().splitlines()[0]
def get(q):
    return run('shell','set -eu;set -o pipefail;'+q,timeout=20)
assert boot==get('cat /proc/sys/kernel/random/boot_id')
rows=list(csv.DictReader((d/'services.tsv').open(),delimiter='\t'))
assert len(rows)==21
cmds=[]
for r in rows:
    x=r['program']
    assert re.fullmatch(r'/(?:system/)?vendor/bin/[\w./@+-]+',x)
    cmds.append(f'od -An -t u1 -N 5 {x};sha256sum {x}')
paths=get(';'.join(cmds)).splitlines()
logs=get('logcat -d -b all -v monotonic -t 25000 -s init:I').splitlines()
assert boot==get('cat /proc/sys/kernel/random/boot_id')
with (d/'abi.tsv').open('x',encoding='utf8') as f:
    print('service','bits','rc','exits','last','sha256','linker',sep='\t',file=f)
    for i,r in enumerate(rows):
        a,b,c,e,cls=map(int,paths[2*i].split())
        assert [a,b,c,e]==[127,69,76,70]
        digest,x=paths[2*i+1].split()
        assert len(digest)==64 and x==r['program']
        n=r['service']
        exits=[j.split('exited',1)[-1] for j in logs if "Service '"+n+"' (pid " in j and ' exited' in j]
        print(n,{1:32,2:64}[cls],len(exits),exits[-1:] )
        print(n,{1:32,2:64}[cls],r['declaration'],len(exits),*exits[-1:],digest,r['linker'],sep='\t',file=f)
