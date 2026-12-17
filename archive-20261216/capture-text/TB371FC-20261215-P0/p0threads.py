import csv,subprocess as sp,sys,json
from pathlib import Path
tp,=Path.home().glob('.local/share/perfetto/prebuilts/trace_processor_shell-*')
for n in sys.argv[1:]:
 marks=[json.loads(l) for l in open(n+'.jsonl')]
 ranges=' union all '.join(f"select {i} i,{int(a*1e9)} a,{int((b+.75)*1e9)} b" for g,i,a,b,h in marks)
 sql=f"""with win as ({ranges}), xx as (select i,t.tid,t.name,st.cpu,st.state,min(st.ts+st.dur,b)-max(st.ts,a) d from thread_state st join thread t using(utid) join process p using(upid) join win on st.ts<b and st.ts+st.dur>a where st.dur>0 and ((p.name='system_server' and t.name in ('android.anim','android.display','android.ui','android.wm')) or t.tid in (15810,15823,16363,16438,16195) or t.name='WMShellMain'))
 select i,tid,name,round(sum(case when state='Running' then d else 0 end)/1e6,2) runms,round(100.*sum(case when state='Running' and cpu<4 then d else 0 end)/sum(case when state='Running' then d else 0 end),1) little,round(max(case when state in ('R','R+') then d else 0 end)/1e6,2) maxready from xx group by i,tid order by i,tid;"""
 p=sp.run([tp,'-Q',sql,n+'.pftrace'],capture_output=True,check=True)
 Path(n+'-sys.csv').write_bytes(p.stdout)
 Path(n+'-tracehealth.txt').write_bytes(p.stderr)
