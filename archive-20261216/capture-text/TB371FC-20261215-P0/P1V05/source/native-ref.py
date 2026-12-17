from pathlib import Path
import hashlib,sys,os,re
root=Path(os.environ['VCENC'])
tag=sys.argv[1]
log=(root/(tag+'.log')).read_text()
assert log.strip().endswith('PASS native store') and log.count('release=0')==2
for h,w in [(1080,1920),(2160,3840)]:
 part=log.split(f'create {w}x{h} rc=0\n',1)[1].split('stop=0',1)[0]
 assert 'config=0 failures=0' in part and 'start=0' in part
 p=root/f'{tag}-native-{h}.hevc'
 csd=p.with_suffix('.hevc.csd').read_bytes()
 data=p.read_bytes()
 assert data.startswith(csd)
 nalus=re.split(b'\x00\x00\x00?\x01',csd)
 assert [x[0]>>1&63 for x in nalus if x]==[32,33,34]
 rows=re.findall(r'^frame=(\d+) bytes=(\d+) pts=(\d+) eos=([01])$',part,re.M)
 assert len(rows)==12
 seq=[]
 for i,row in enumerate(rows):
  k,n,t,e=map(int,row)
  assert (k,t,e)==(i,1000000+i*1000000//30,int(i==11))
  assert n>0
  seq.append((k,n,t))
 assert sum(n for k,n,t in seq)==len(data)
 print(p.name,len(data),'csd',len(csd),'NALs',[len(x) for x in nalus if x])
 from ref import verify
 verify(p,seq,w,h,len(seq))
