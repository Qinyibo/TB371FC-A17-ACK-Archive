from pathlib import Path
import subprocess as sp,sys,csv,json,io,math,statistics as st,collections as co
tp,=Path.home().glob('.local/share/perfetto/prebuilts/trace_processor_shell-*')
valid=('Late Present','Early Present','On-time Present')
def rows(q,name):
 r=sp.run([tp,'-Q',q,n+'.pftrace'],capture_output=True,text=True,check=True)
 if name: Path(n+'-'+name+'.csv').write_text(r.stdout)
 return list(csv.DictReader(io.StringIO(r.stdout)))
for n in sys.argv[1:]:
 assert not rows("select name,value from stats where severity='data_loss' and value>0",'loss')
 f=rows(Path('frames.sql').read_text(),'p0frames')
 ev=rows("""select s.ts,s.name from slice s join thread_track tt on s.track_id=tt.id join thread t using(utid) where t.name='InputDispatcher' and (s.name glob 'publishMotionEvent*swipe-up*action=MOVE*' or s.name='interceptKeyBeforeDispatching') order by s.ts""",'dispatch')
 sf={r['display_frame_token']:1000*float(r['start_s'])+float(r['dur_ms']) for r in f if r['layer_name']=='[NULL]' and r['present_type'] in valid}
 if n.endswith('d'):
  sql=Path('p01lat.sql').read_text().replace('t.tid=1232',"t.tid=p.pid and p.name='com.android.launcher3'").replace('t.tid=1311',"t.name='RenderThread' and p.name='com.android.launcher3'").replace('t.tid=577',"t.tid=p.pid and p.name like '%surfaceflinger'").replace('using(utid) where','using(utid) join process p using(upid) where')
  rows(sql,'lat')
  sp.run(['python3','p01lat.py',n],check=True)
 groups=co.defaultdict(list)
 for line in open(n+'.jsonl'):
  g,i,a,b,_=json.loads(line)
  assert float(f[0]['trace_start'])<=a<b+.75<=float(f[0]['trace_end'])
  data=[r for r in f if 'VRI-com.android.launcher3/' in r['layer_name'] and a<=float(r['start_s'])<b+.75]
  app=[(float(r['start_s']),sf[r['display_frame_token']]) for r in data if r['present_type'] in valid and r['display_frame_token'] in sf]
  pts=sorted(set(v for _,v in app))
  gaps=[y-x for x,y in zip(pts,pts[1:])]
  assert gaps and min(gaps)>0
  start=[int(r['ts'])/1e9 for r in ev if a<=int(r['ts'])/1e9<=b+.03 and (r['name']=='interceptKeyBeforeDispatching')==(g=='recents')]
  first=None
  if start and g in ['switch','recents','returnhome']:
   first=round(min(v for t,v in app if t>=min(start))-min(start)*1000,2)
  groups[g].append((data,gaps,first))
 for g,trial in groups.items():
  assert len(trial)==3
  data=sum((x[0] for x in trial),[])
  gaps=sum((x[1] for x in trial),[])
  d=sorted(float(r['dur_ms']) for r in data)
  bad=lambda r:r['jank_severity_type'] in ['Partial','Full']
  j=sum(map(bad,data))
  print(n,g,'bad',j,len(d),round(100*j/len(d),2),[sum(map(bad,x[0])) for x in trial],'P50-95-99',[d[math.ceil(len(d)*q)-1] for q in (.5,.95,.99)],'gaps',sum(x>10 for x in gaps),len(gaps),round(max(gaps),2),'first',[x[-1] for x in trial],flush=True)
