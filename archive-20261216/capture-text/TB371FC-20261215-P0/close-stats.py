from pathlib import Path
import sys,subprocess as sp,io,csv,statistics as st,json,collections as co
tp,=Path.home().glob('.local/share/perfetto/prebuilts/trace_processor_shell-*')
def query(n,sql,out):
 r=sp.run([tp,'-Q',sql,n+'.pftrace'],capture_output=True,text=True,check=True)
 Path(out+'.csv').write_text(r.stdout)
 return list(csv.DictReader(io.StringIO(r.stdout)))
for n in sys.argv[1:]:
 h=144 if n.endswith('-default') else int(n.split('-')[-1])
 p=Path(n+'.pftrace').read_bytes()
 assert p and p.count(b'\r\n')==p.count(b'\n')
 Path(n+'-raw.pftrace').write_bytes(p.replace(b'\r\n',b'\n'))
 v=query(n+'-raw',"""select ts,extract_arg(arg_set_id,'time') stamp,extract_arg(arg_set_id,'seq') seq,extract_arg(arg_set_id,'high_prec') hp from ftrace_event where name='drm_vblank_event' order by ts""",n+'-vblank')
 assert len(v)>100
 d=[(int(y['stamp'])-int(x['stamp']))/1e6 for x,y in zip(v,v[1:]) if int(y['seq'])==int(x['seq'])+1]
 print(n,len(v),len(d),round(st.median(d),5),round(sorted(d)[int(.95*len(d))],5),co.Counter(x['hp'] for x in v),sum(abs(x-1000/h)>.5 for x in d))
 f=query(n+'-raw',"""select ts,dur,layer_name,display_frame_token token,present_type,jank_severity_type sev,jank_type from actual_frame_timeline_slice order by ts""",n+'-frames')
 marks=[json.loads(l) for l in open(n+'.jsonl')]
 assert len(marks)==6
 waits=query(n+'-raw',"""select t.tid,s.ts,s.dur from slice s join thread_track tt on s.track_id=tt.id join thread t using(utid) where s.name='waitForBufferRelease'""",n+'-waits')
 for tid in (1230,1311):
  times=[int(x['dur'])/1e6 for x in waits if int(x['tid'])==tid and any(0<=int(x['ts'])-float(m[2])*1e9<1e9 for m in marks)]
  print(tid,len(times),round(sum(times),3),round(max(times),3) if times else '-')
 for layer in ['NotificationShade','[NULL]']:
  rows=[x for x in f if layer in x['layer_name'] and any(0<=int(x['ts'])-float(m[2])*1e9<1e9 for m in marks)]
  assert rows
  bad=[x for x in rows if x['sev'] in ('Partial','Full')]
  print(layer,len(bad),len(rows),round(len(bad)*100/len(rows),2),co.Counter(x['jank_type'] for x in bad),co.Counter(x['present_type'] for x in rows))

