from pathlib import Path
import re,csv,json,collections,bisect,itertools
patt=re.compile(r'([0-9]+)\.([0-9]{6}): dwc3_(gadget_giveback|ep_queue): ep1out: req \w+ length (\d+)/16384 zsI ==> (-?\d+)')
def one(run):
 p=Path(run)
 summary=json.loads((p/'summary.json').read_text())['out']
 trace=(p/'trace.txt').read_text()
 a,b=map(int,re.search(r'entries-written: (\d+)/(\d+)',trace).groups())
 assert a==b
 host=collections.defaultdict(list)
 with (p/'report.csv').open(encoding='latin-1') as f:
  for r in csv.reader(f):
   if len(r)>31 and r[0].strip().endswith('UCX') and r[2].strip()=='26' and not int(r[30],16)&1:
    host[r[20]].append(int(r[31],16))
 sizes=max(host.values(),key=sum)
 assert sum(sizes)==summary['bytes_submit_complete_device'][0]
 ends=list(itertools.accumulate(sizes))
 depth=8
 pos=0
 gaps=[]
 events=patt.findall(trace)
 assert len(events)==trace.count("dwc3_gadget_giveback: ep1out: req ")+trace.count("dwc3_ep_queue: ep1out: req ")
 prev=0
 for sec,us,op,n,res in events:
  t=int(sec)*10**6+int(us)
  assert t>=prev
  prev=t
  if op=='ep_queue':
   assert int(res)==-115 and not int(n)
   if depth==0: gaps[-1].append(t-gaps[-1][0])
   depth+=1
  else:
   assert not int(res)
   pos+=int(n)
   depth-=1
   if depth==0:
    idx=bisect.bisect_left(ends,pos)
    gaps.append([t,pos,ends[idx]-pos,int(n)])
  assert 0<=depth<=8,(run,t,depth)
 assert pos==summary['bytes_submit_complete_device'][2] and depth==8
 mid=[g for g in gaps if g[2]>0]
 print(run, 'starved',len(gaps),'mid_request',len(mid),'resumed',sum(g[1]<pos for g in mid),'longest_refill_us',max((g[4] for g in mid if g[1]<pos),default=None),'last_mid',mid[-1:] if mid else [],'final_pos',pos)
 for ts,step,left,n,refill in mid:
  print('  %.6f'%(ts/1e6),step,left,refill, 'resumed' if step<pos else 'stall')
 return mid
for n in ['off-a','off-b','off-c','cmd-a','cmd-b','cmd-1g']:one(n)
