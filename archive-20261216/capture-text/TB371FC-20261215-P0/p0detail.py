import subprocess as sp,sys,csv,json,collections as co,math
from pathlib import Path
tp,=Path.home().glob('.local/share/perfetto/prebuilts/trace_processor_shell-*')
def q(s):
 p=sp.run([tp,'-Q',s,base+'.pftrace'],capture_output=True,text=True,check=True)
 return list(csv.DictReader(p.stdout.splitlines()))
for base in sys.argv[1:]:
 slow=list(csv.DictReader(open(base+'-slow.csv')))
 spans=' union all '.join(f"select {r['surface_frame_token']} tok,{r['display_frame_token']} dt" for r in slow if r['display_frame_token']!='[NULL]')
 marks=[json.loads(x)[:4] for x in Path(base+'.jsonl').read_text().splitlines() if json.loads(x)[1]>0]
 ranges=' union all '.join(f"select '{g}' g,{i} i,{int(t*1e9)} a,{int(e*1e9)} b" for g,i,t,e in marks)
 com=f"""with win as ({spans}), data as (
 select distinct tok,dt,a.ts start,a.ts+a.dur endt,ex.ts pred,ex.ts+ex.dur deadline,sf.ts sfstart,sf.ts+sf.dur present,sfex.ts+sFex.dur due,a.jank_type app,sf.jank_type sfj,a.on_time_finish ontime from win join actual_frame_timeline_slice a on a.surface_frame_token=tok and a.display_frame_token=dt and a.layer_name like '%VRI-com.android.launcher3/%' left join expected_frame_timeline_slice ex on ex.surface_frame_token=tok and ex.upid=a.upid left join actual_frame_timeline_slice sf on sf.display_frame_token=dt and sf.surface_frame_token is null left join expected_frame_timeline_slice sfex on sfex.display_frame_token=dt and sfex.surface_frame_token is null)
 """
 def out(tag,sql):
  rows=q(sql)
  if rows:
   with open(base+'-'+tag+'.csv','w') as f:
    w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
 out('breakdown',com+"""select tok,dt,start,round((start-pred)/1e6,3) start_lag,round((deadline-pred)/1e6,3) budget,round((endt-start)/1e6,3) duration,round((sfstart-endt)/1e6,3) tosf,round((present-sfstart)/1e6,3) sfdur,round((present-due)/1e6,3) late,ontime,app,sfj from data order by start""")
 out('wait',com+"""select tok,t.tid,t.name,s.state,round(sum(min(endt,s.ts+s.dur)-max(start,s.ts))/1e6,3) ms,round(max(min(endt,s.ts+s.dur)-max(start,s.ts))/1e6,3) peak from data join thread_state s on s.ts<endt and s.ts+s.dur>start join thread t using(utid) where t.tid in (16363,16438,15810,15823,16415) and s.dur>0 group by tok,t.tid,s.state order by tok,t.tid,ms desc""")
 out('gpu',com+"""select tok,extract_arg(s.arg_set_id,'pid') tid,count(*) submits,round(max(extract_arg(s.arg_set_id,'elapsed'))/1e6,3) maxms,round(sum(extract_arg(s.arg_set_id,'elapsed'))/1e6,3) totalms from data join ftrace_event s on s.ts between start and present where s.name='msm_gpu_submit_retired' group by tok,tid order by tok,tid""")
 out('freq',f"""with win as ({ranges}),freq as (select c.ts,lead(c.ts) over(partition by cpu order by c.ts) endt,cpu,value from counter c join cpu_counter_track t on t.id=c.track_id where cpu in (0,4,7) and t.name='cpufreq'),bins as (select g,i,b+(value*100000000) l,b+(value+1)*100000000 h,value bin from win cross join (select -1 value union all select 0 union all select 1 union all select 2 union all select 3 union all select 4))
 select g,i,bin,cpu,round(sum(value*(min(endt,h)-max(ts,l)))/1e11,1) mhz,round(sum((min(endt,h)-max(ts,l)))/1e6,1) valid_ms from bins join freq on ts<h and endt>l group by g,i,bin,cpu order by g,i,bin,cpu""")
 rows=list(csv.DictReader(open(base+'-cores.csv')))
 for scene in set(r['g'] for r in rows):
  for thread in ['L','LRenderThread','SF','SFRenderEngine','UI']:
   d=[r for r in rows if r['g']==scene and r['thread']==thread]
   print(base,scene,thread,*[round(sum(float(r['ms'])*float(r[k]) for r in d)/sum(float(r['ms']) for r in d),1) for k in ('big','mid','little')])
