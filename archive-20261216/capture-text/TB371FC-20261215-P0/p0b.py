import subprocess as sp,sys,csv,json,math,collections as co
from pathlib import Path
def query(s):
 result=sp.run([tp,'-Q',s,base+'.pftrace'],capture_output=True,text=True,check=True)
 return list(csv.DictReader(result.stdout.splitlines()))
def dump(s,rows):
 if not rows: raise ValueError(s)
 with open(base+'-'+s+'.csv','w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
for base in sys.argv[1:]:
 tp,=Path.home().glob('.local/share/perfetto/prebuilts/trace_processor_shell-*')
 marks=[json.loads(x)[:4] for x in Path(base+'.jsonl').read_text().splitlines() if json.loads(x)[1]>0 and json.loads(x)[0] in ('backhome','page','jelly','recents','switch')]
 ranges=' union all '.join(f"select '{g}' g,{i} i,{int(t*1e9)} a,{int((e+.75)*1e9)} b" for g,i,t,e in marks)
 frames=query(Path('frames.sql').read_text())
 dump('p0frames',frames)
 cpu=query(f"""with win as ({ranges}), data as (
 select g,i,case p.name when 'com.android.launcher3' then 'L' when 'com.android.systemui' then 'UI' else 'SF' end||case when t.tid=p.pid then '' else t.name end thread,s.cpu,min(b,s.ts+s.dur)-max(a,s.ts) d
 from thread_state s join thread t using(utid) join process p using(upid) join win on s.ts<b and s.ts+s.dur>a
 where p.name in ('com.android.launcher3','com.android.systemui','/system/bin/surfaceflinger') and (t.tid=p.pid or t.name in ('RenderThread','RenderEngine','TASKBAR_UI_THRE')) and s.state='Running' and s.dur>0)
 select g,i,thread,round(sum(d)/1e6,2) ms,round(100.*sum((cpu=7)*d)/sum(d),1) big,round(100.*sum((cpu between 4 and 6)*d)/sum(d),1) mid,round(100.*sum((cpu<4)*d)/sum(d),1) little from data group by g,i,thread order by g,i,thread""")
 if cpu:dump('cores',cpu)
 stats=[]; slow=[]
 for g,i,t,e in marks:
  assert float(frames[0]['trace_start'])<=t and float(frames[-1]['trace_end'])>=e+.75
  x=[r for r in frames if t<=float(r['start_s'])<e+.75 and 'VRI-com.android.launcher3/' in r['layer_name']]
  j=[r for r in x if r['jank_severity_type'] in ('Partial','Full')]
  dur=sorted(float(r['dur_ms']) for r in x)
  m=len(dur); run=worst=0
  for r in x:
   run=run+1 if r in j else 0; worst=max(worst,run)
  def pct(k):return dur[math.ceil(k*m/100)-1]
  stats.append(dict(scene=g,i=i,n=m,j=len(j),pct=round(100*len(j)/m,2),p50=pct(50),p95=pct(95),p99=pct(99),run=worst,appmiss=sum('App Deadline Missed' in r['jank_type'] for r in x),unknown=sum(r['jank_severity_type']=='Unknown' for r in x)))
  print(base,*stats[-1].values(),*[u['thread']+':'+','.join(u[k] for k in ('big','mid','little')) for u in cpu if u['g']==g and int(u['i'])==i and u['thread'] in ('L','LRenderThread','SF','SFRenderEngine')])
  for f in sorted(j,key=lambda r:-float(r['dur_ms']))[:4]:
   sf=[r for r in frames if r['layer_name']=='[NULL]' and r['display_frame_token']==f['display_frame_token']]
   slow.append(dict(scene=g,i=i,release_ms=round((float(f['start_s'])-e)*1000,2),**f,sf=[(r['start_s'],r['dur_ms'],r['jank_type']) for r in sf]))
 dump('metrics',stats);dump('slow',slow)
