from pathlib import Path
import sys,csv,json,subprocess as sp,statistics as st
tp,=Path.home().glob('.local/share/perfetto/prebuilts/trace_processor_shell-*')
for n in sys.argv[1:]:
 marks=[json.loads(l) for l in open(n+'.jsonl')]
 ranges=' union all '.join(f"select {k} i,{int(a*1e9)} a,{int((b+.75)*1e9)} b" for k,(_,i,a,b,h) in enumerate(marks,1))
 def q(s,f):
  p=sp.run([tp,'-Q',s,n+'.pftrace'],capture_output=True,check=True)
  Path(n+'-'+f+'.csv').write_bytes(p.stdout)
  Path(n+'-health.log').write_bytes(p.stderr)
 q(f"""with win as ({ranges}), data as (select t.tid,t.name,s.cpu,min(s.ts+s.dur,w.b)-max(w.a,s.ts) d from sched s join thread t using(utid) join process p using(upid) join win w on s.ts<w.b and s.ts+s.dur>w.a where p.pid in (355,15810) and s.dur>0)
 select tid,name,round(sum(d)/1e6,3) ms,group_concat(distinct cpu) cpus,round(100.*sum((cpu=7)*d)/sum(d),1) big,round(100.*sum((cpu between 4 and 6)*d)/sum(d),1) mid,round(100.*sum((cpu<4)*d)/sum(d),1) little from data group by tid order by ms desc""",'sfcores')
 q(f"""with win as ({ranges}), slices as (select i,s.ts,s.dur,s.name from slice s join thread_track tt on s.track_id=tt.id join thread t using(utid) join win w on s.ts>=a and s.ts<b where t.tid=15810 and s.dur>0 and (s.name glob 'commit [0-9]*' or s.name glob 'composite [0-9]*'))
 select x.i,substr(x.name,8) token,x.ts,round(x.dur/1e6,4) commit_ms,round(y.dur/1e6,4) composite_ms,round((x.dur+y.dur)/1e6,4) sum_ms,round((y.ts+y.dur-x.ts)/1e6,4) span_ms from slices x join slices y on substr(x.name,8)=substr(y.name,11) and x.i=y.i where x.name like 'commit %' and y.name like 'composite %' order by x.ts""",'pairs')
 if n.startswith('r2'):continue
 frames=list(csv.DictReader(open(n+'-p0frames.csv')))
 result=[]
 for g,i,a,b,h in marks:
  f=[r for r in frames if a<=float(r['start_s'])<b+.75 and 'VRI-com.android.launcher3/' in r['layer_name']]
  dt={r['display_frame_token'] for r in f if r['present_type'] in ('Late Present','Early Present','On-time Present')}
  present=sorted([float(r['start_s'])+float(r['dur_ms'])/1000 for r in frames if r['display_frame_token'] in dt and r['layer_name']=='[NULL]' and r['present_type'] in ('Late Present','Early Present','On-time Present')])
  result.append([i,len(present),round((len(present)-1)/(present[-1]-present[0]),1),round(1000*max(y-x for x,y in zip(present,present[1:])),2)])
 Path(n+'-present.json').write_text(json.dumps(result))
 print(n,result)
