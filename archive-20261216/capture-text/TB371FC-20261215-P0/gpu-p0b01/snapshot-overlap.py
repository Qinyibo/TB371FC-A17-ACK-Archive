import json,sys,csv,subprocess as sp,io
from pathlib import Path
tp,=Path.home().glob('.local/share/perfetto/prebuilts/trace_processor_shell-*')
for tag in sys.argv[1:]:
 marks=[json.loads(l) for l in Path(tag+'.jsonl').read_text().splitlines()]
 inside=' or '.join(f'(f.ts/1e9 between {m[2]} and {m[3]+.75})' for m in marks)
 sql=f"""with tasks as (select s.ts,s.dur,p.name from slice s join slice h on s.parent_id=h.id join slice p on h.parent_id=p.id where s.name='uploadHardwareBitmap' and p.name glob 'getSnapshotFromDisk*'), frames as (select f.ts,f.dur,jank_severity_type in ('Full','Partial') as j,f.jank_type from actual_frame_timeline_slice f where layer_name like '%VRI-com.android.launcher3/%' and f.dur>0 and ({inside})), stats as (select *,exists(select 1 from tasks q where q.ts<f.ts+f.dur and q.ts+q.dur>f.ts) as overlap from frames f) select overlap,count(*),sum(j),sum(j and jank_type like '%App Deadline%'),sum(j and jank_type like '%Scheduling%'),sum(j and jank_type like '%GPU%') from stats group by 1;"""
 print(tag,sp.run([tp,'-Q',sql,tag+'.pftrace'],capture_output=True,text=True,check=True).stdout)
