"""Extract only aggregate boot memory counters from local TB371FC experiment text logs."""
from pathlib import Path
import re, json, csv, collections, os
start=Path('D:/capture')
roots=[p for p in start.iterdir() if p.is_dir() and re.match(r'(test-(2[0-9]{2}|1[89][0-9])|TB371FC-(202612|281-))',p.name,re.I)]
patterns={'mem':rb'MemTotal[:= ]+\s*([0-9]{6,8})','pool':rb'software IO TLB: mapped [^\n]{1,100}?\(([0-9]+)MB\)','free':rb'Memory: ([0-9]{6,8})K/[0-9]{6,8}K available','base':rb'Memory: [0-9]{6,8}K/([0-9]{6,8})K available','code':rb'(\d+)K kernel code','data':rb'(\d+)K rwdata','rodata':rb'(\d+)K rodata','init':rb'(\d+)K init,','bss':rb'(\d+)K bss,','reserved':rb'(\d+)K reserved,','cma':rb'(\d+)K cma-reserved','initrd':rb'Freeing initrd memory: (\d+)K','freed':rb'Freeing unused kernel memory: (\d+)K','splash':rb'([a-z0-9_-]*splash@9c000000)'}
r={k:re.compile(p) for k,p in patterns.items()}
def read(f):
    data=f.read_bytes()
    if b'MemTotal' not in data and b'K available (' not in data and b'IO TLB: mapped' not in data:return
    d={k:t.group(1).decode('ascii') for k,p in r.items() if (t:=p.search(data))}
    if d.get('mem','0').startswith('7') or d.get('base','0').startswith('8'):
        d['file']=str(f.relative_to(start))
        return d
rows=[]
size=0
seen=0
for root in roots:
    for base,dirs,files in os.walk(root):
        if len(Path(base).relative_to(root).parts)>5:dirs[:]=[]
        dirs[:]=[d for d in dirs if d not in {'.git','private-blobs','unpacked','system','vendor','out','data','node_modules'}]
        for n in files:
            p=Path(base,n)
            if p.suffix.lower() not in ('.txt','.log','.csv','.tsv',''):continue
            if not re.search('cpu|mem|dmesg|kmsg|wait|serial|cdc|check|boot|capture|uptime|baseline|start|console|kernel|adb|health|stats|live|ram|recovery|probe|status|before|after|first|info',n,re.I):continue
            s=p.stat().st_size
            if not (60<=s<=3000000):continue
            seen+=1
            size+=s
            row=read(p)
            if row:rows.append(row)
rows.sort(key=lambda x:x['file'])
with open('boots.tsv','w',newline='',encoding='utf-8') as o:
 w=csv.DictWriter(o,fieldnames=['file',*r.keys()],delimiter='\t')
 w.writeheader();w.writerows(rows)
print('narrowed',len(roots),'test roots',seen,'text files',size//1048576,'MiB')
print('matched',len(rows),'rows')
for field in ['mem','pool','base']:print(field,collections.Counter(v[field] for v in rows if field in v).most_common(12))
