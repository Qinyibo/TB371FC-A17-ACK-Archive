"""Read-only comparison of captured QTI slot selection to two same-device link lists."""
from pathlib import Path
import sys,hashlib,re,csv,collections
q,archive,run,output=map(Path,sys.argv[1:])
blob=q.read_bytes()
assert hashlib.sha256(blob).hexdigest()=='017c26d0b43476e9391c9a756644243c133cbb2961192569791d46de0d12924f'
assert all(blob[a:].split(b'\0',1)[0]==s for a,s in [(0x7807,b'%s/%s%s'),(0x8701,b'/dev/block/bootdevice/by-name'),(0x77de,b'_a'),(0x822a,b'_b'),(0x8589,b'%s%s')])
def load(p):
    b=p.read_bytes()
    print(p.name,hashlib.sha256(b).hexdigest())
    return b.decode('utf-8-sig')
fb=load(archive/'getvar-all-now.txt')
assert 'serialno:TB371FC-UNIT-A' in fb and 'product:spinel' in fb and 'current-slot:a' in fb
paths=[]
for name in ['byname_bootdevice.txt','byname_plain.txt']:
    links=re.findall(r'\s([^\s/]+_[ab]) -> /dev/block/([^\s]+)',load(archive/name))
    assert len(links)==len(dict(links)) and len(links)>30
    paths.append(dict(links))
    assert paths[-1]['boot_a']=='sde11'
state=load(run/'state.txt')
assert 'TB371FC-UNIT-A' in state and 'boot_a -> /dev/block/sde11' in state
assert 'Failed to write back entry for xbl_a' in load(run/'hal.txt')
syscalls=load(run/'syscalls')
assert '/dev/block/sdb' in syscalls and 'EPERM' in syscalls
def lun(p):
    return re.fullmatch(r'(sd[a-f])\d+',p)[1]
names=[]
groups=collections.defaultdict(list)
with output.open('x',newline='',encoding='utf8') as f:
    writer=csv.writer(f,delimiter='\t',lineterminator='\n')
    writer.writerow(('ordinal','base','historical_A','historical_B','predicted_A_parent','observation'))
    for off in range(0,0xaf8,0x48):
        base=blob[0x8842+off:0x8842+off+0x48].split(b'\0')[0].decode('ascii')
        assert base not in names and re.fullmatch(r'[-A-Za-z0-9_]+',base)
        names.append(base)
        a,b=(paths[0].get(base+s) for s in ['_a','_b'])
        assert [a,b]==[paths[1].get(base+s) for s in ['_a','_b']]
        parent='-'
        status='absent-in-old-list'
        if a and b:
            parent=lun(a)
            groups[parent].append(base)
            status='predicted-only'
            if base=='xbl':
                assert a=='sdb1' and b=='sdc1'
                status='sdb-write-failed-on-device'
        elif a or b:
            status='incomplete-pair'
        writer.writerow((len(names),base,a,b,parent,status))
print('candidates',len(names),'paired',sum(map(len,groups.values())))
for parent,entries in groups.items():print(parent,len(entries),','.join(entries))
print('Other A/B bases omitted from this static table:',sorted({n[:-2] for n in paths[0]}-set(names)))
