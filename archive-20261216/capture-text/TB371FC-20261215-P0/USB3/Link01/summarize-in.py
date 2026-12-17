import sys,re,subprocess as sp,collections as co,csv,json
from pathlib import Path
def analyze(folder):
 p=Path(folder)
 if not (p/'report.csv').exists(): sp.run(['tracerpt',p/'usb.etl','-of','CSV','-o',p/'report.csv','-summary',p/'summary.txt','-y'],check=True,stdout=sp.PIPE,timeout=70)
 rows=[json.loads(s) for s in (p/'events.jsonl').read_text().splitlines()]
 start=next(r[2] for r in rows if r[0]=='read-start')
 end=next(r[2] for r in rows if r[0] in ['host-cancel','both-sha'])
 trace=(p/'trace.txt').read_text()
 used,total=map(int,re.search(r'entries-written: (\d+)/(\d+)',trace).groups())
 submitted=co.defaultdict(dict); done=co.defaultdict(list); requests=co.defaultdict(list)
 with (p/'report.csv').open(encoding='mbcs',errors='replace') as f:
  for r in csv.reader(f):
   if len(r)<32 or not r[0].strip().endswith('UCX') or r[2].strip() not in ('26','27'):continue
   t=(int(r[16])-116444736000000000)/10000000-start
   key=(r[20],int(r[30],16)&1)
   req=(r[21],r[22],r[23]); n=int(r[31],16)
   if r[2].strip()=='26':
    if req in submitted[key]: raise ValueError('duplicate IRP')
    submitted[key][req]=(t,n)
    requests[key].append((t,n))
   else:
    sent=submitted[key].pop(req,None)
    done[key].append((t,n,int(r[26],16),None if sent is None else sent[0]))
 dev=max((d for d,i in done if i),key=lambda d:sum(x[1] for x in done[d,1]))
 results={'run':folder,'duration':round(end-start,5),'ftrace':[used,total]}
 for i,direction in enumerate(['out','in']):
  key=(dev,i)
  devrows=[(float(t),int(n),int(rc)) for t,n,rc in re.findall(r'([0-9.]+): dwc3_gadget_giveback: ep1'+direction+r': req \w+ length (\d+)/\d+ \w+ ==> (-?\d+)',trace)]
  sums=[sum(v[1] for v in l) for l in (requests[key], done[key], devrows)]
  elapsed=[t-s for t,n,rc,s in done[key] if s!=None]
  results[direction]=dict(bytes_submit_complete_device=sums,submitted=len(requests[key]),completed=len(done[key]),bad_status=sum(bool(v[2]) for v in done[key]),errors=sum(bool(v[2]) for v in devrows),pending=[(round(t,4),n) for t,n in submitted[key].values()],end_host=round(done[key][-1][0],5),last_board=devrows[-1][0] if devrows else None,longest_ms=round(1000*max(elapsed),2))
  results[direction]['max_board_completion_gap_ms']=round(max((y[0]-x[0] for x,y in zip(devrows,devrows[1:])),default=0)*1000,4)
  results[direction]['max_host_completion_gap_ms']=round(max((y[0]-x[0] for x,y in zip(done[key],done[key][1:])),default=0)*1000,4)
 print(json.dumps(results))
 (p/'summary.json').write_text(json.dumps(results,indent=2))
for d in sys.argv[1:]:analyze(d)
