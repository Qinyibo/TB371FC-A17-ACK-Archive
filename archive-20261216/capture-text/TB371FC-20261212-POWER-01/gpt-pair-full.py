from gate2 import run,adb,sn,battery,root
import subprocess as sp,struct,zlib,csv,hashlib,sys
from pathlib import Path
assert __debug__
mode,tag=sys.argv[1:]
assert mode in ('recovery','device') and tag.isalnum()
battery(mode)
base=root/'boot-control'
d=base/('gpt-'+tag)
d.mkdir()
def info(cmd):
    return run('shell','set -eu;'+cmd)
def save(name,data):
    path=d/name
    with path.open('xb') as f:f.write(data)
    assert path.read_bytes()==data
def read(dev,lba,n):
    assert dev in ('sdb','sde') and 0<=lba and 1<=n<=16
    raw=sp.check_output([adb,'-s',sn,'exec-out',f'dd if=/dev/block/{dev} bs=4096 skip={lba} count={n} status=none'],timeout=12)
    assert len(raw)==4096*n,(dev,len(raw),raw[:40])
    return raw
def image(dev,lba,n):
    data=read(dev,lba,n)
    assert data==read(dev,lba,n)
    save(f'{dev}-{lba}-{n}.bin',data)
    return data
def header(dev,pos,other):
    raw=image(dev,pos,1)
    h=bytearray(raw)
    assert h[:8]==b'EFI PART'
    size,crc=struct.unpack_from('<II',h,12)
    assert 92<=size<=4096 and struct.unpack_from('<QQ',h,24)==(pos,other)
    struct.pack_into('<I',h,16,0)
    assert zlib.crc32(h[:size])==crc
    start,n,w,tc=struct.unpack_from('<QIII',h,72)
    assert w==128 and 1<=n<=256
    count=(n*w+4095)//4096
    lo,hi=struct.unpack_from('<QQ',h,40)
    assert 2<lo<hi<last
    assert (pos==1 and start==2 and start+count<=lo) or (pos==last and start>hi and start+count<=last)
    table=image(dev,start,count)[:n*w]
    assert zlib.crc32(table)==tc
    print(dev,'header',pos,'CRC OK table',start,n,w,'CRC OK')
    assert lo==6 and hi==last-5
    packed=image(dev,start,4)
    assert packed[:len(table)]==table
    return raw[40:72],table
tables={}
for dev,sectors in [('sdb',16384),('sde',4194304)]:
    assert info(f'cd /sys/class/block/{dev};cat size queue/logical_block_size').split()==[str(sectors),'4096']
    last=sectors//8-1
    mbr=image(dev,0,1)
    assert mbr[510:512]==b'\x55\xaa' and mbr[450]==0xee
    key,table=header(dev,1,last)
    assert header(dev,last,1)==(key,table)
    tables[dev]=table
    if tag!='baseline':
        old=(base/'gpt-baseline'/f'{dev}-2-4.bin').read_bytes()[:len(table)]
        assert len(old)==len(table)
        for i in range(0,len(table),128):
            e=table[i:i+128]
            b=old[i:i+128]
            if e!=b:
                name=e[56:].decode('utf-16-le').rstrip(chr(0))
                print('delta',name,hex(b[54]),'to',hex(e[54]))
                assert e[:54]==b[:54] and e[55:]==b[55:] and name.endswith('_a')
    
    print(dev,'primary = backup')
def rows(file):
    with (base/'readonly-map'/file).open(encoding='utf8') as f:return list(csv.DictReader(f,delimiter='\t'))
sizes={r['base']:r for r in rows('size-check.tsv')}
mapping={}
for r in rows('targets.tsv'):
    for slot in 'AB':
        if r['historical_'+slot]:
            name=r['base']+'_'+slot.lower()
            mapping[name]=(r['historical_'+slot],int(sizes[r['base']]['now_'+slot]))
assert len(mapping)==44
live=info('for f in /sys/class/block/sd*[0-9];do cat "$f/uevent";cat "$f/size";done')
save('nodes.txt',live.encode())
nodes={}
for record in live.split('MAJOR=')[1:]:
    lines=record.splitlines()
    parsed=dict(s.split('=',1) for s in lines if '=' in s)
    if 'PARTNAME' in parsed:
        nodes[parsed['PARTNAME']]=(parsed['DEVNAME'],int(lines[-1])*512)
links=info('for n in '+' '.join(mapping)+';do readlink -f /dev/block/by-name/$n;done').split()
assert len(links)==len(mapping)
for (name,(node,size)),link in zip(mapping.items(),links):
    assert nodes[name]==(node,size) and link=='/dev/block/'+node,(name,nodes[name],node,size,link)
    if node[:3]=='sdc':
        assert name in ('xbl_b','xbl_config_b')
        continue
    offset=(int(node[3:])-1)*128
    entry=tables[node[:3]][offset:offset+128]
    assert entry[56:].decode('utf-16-le').rstrip('\x00')==name
    first,end=struct.unpack_from('<QQ',entry,32)
    assert (end-first+1)*4096==size
    if name.endswith('_a') or name=='boot_b':print(name,node,hex(entry[54]))
print('22 pairs OK, A parents',sorted({n[:3] for k,(n,s) in mapping.items() if k.endswith('_a')}))
sums=''.join(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+f.name+'\n' for f in sorted(d.iterdir()))
save('SHA256SUMS',sums.encode())
print('verified',d,hashlib.sha256(sums.encode()).hexdigest())
