import sys, json, subprocess as sp,csv,io,math,statistics as stat
from pathlib import Path
tp,=Path.home().glob('.local/share/perfetto/prebuilts/trace_processor_shell-*')
def analyze(tag):
 marks=[json.loads(s) for s in Path(tag+'.jsonl').read_text().splitlines()]
 query=Path('frames.sql').read_text()+"""
select s.ts/1e9 t, s.dur/1e6 d, s.name evt,p.name process from slice s join thread_track tt on tt.id=s.track_id join thread t using(utid) join process p using(upid) where s.name in ('tc_flush','waitForBufferRelease','uploadHardwareBitmap') and s.dur>0;
select ts/1e9 t,name evt,extract_arg(arg_set_id,'id') id,extract_arg(arg_set_id,'pid') pid,extract_arg(arg_set_id,'elapsed') elapsed,extract_arg(arg_set_id,'fence_context') ctx,extract_arg(arg_set_id,'fence_seqno') sn,extract_arg(arg_set_id,'name') ring from ftrace_event where name in ('msm_gpu_submit','msm_gpu_submit_flush','msm_gpu_submit_retired','drm_sched_job_run','drm_sched_job_done') order by ts;
select name,value from stats where severity='data_loss' and value>0;"""
 r=sp.run([tp,'-Q',query,tag+'.pftrace'],capture_output=True,text=True,check=True)
 def read(v):return list(csv.DictReader(io.StringIO(v)))
 frames,sl,jobs,loss=[read(x) for x in r.stdout.strip().split('\n\n')]
 if loss:raise RuntimeError(loss)
 queued={};running={};bind={};wait=[];work=[];run=[];active=[]
 def inside(t):return any(mark[2]<=t<mark[3]+.75 for mark in marks)
 for j in jobs:
  t=float(j['t']);ev=j['evt'];idx=j['id'];k=j['ctx'],j['sn']
  if ev=='msm_gpu_submit':queued[idx]=t
  elif ev=='msm_gpu_submit_flush' and idx in queued:
   if inside(queued[idx]):wait.append((t-queued[idx])*1000)
  elif ev=='msm_gpu_submit_retired' and inside(t):run.append(float(j['elapsed'])/1e6)
  elif ev=='drm_sched_job_run' and j['ring']=='msm-vm-bind':bind[k]=t
  elif ev=='drm_sched_job_done' and k in bind and inside(bind[k]):work.append((t-bind[k])*1000)
 def pk(x):return round(max(x),3) if x else None
 def mx(ev):return pk([float(x['d']) for x in sl if x['evt']==ev and inside(float(x['t']))])
 gaps=[];fps=[];data=[]
 for group,i,s,e,_ in marks:
  if not float(frames[0]['trace_start'])<=s<e+.75<=float(frames[0]['trace_end']):raise RuntimeError(tag)
  rows=[x for x in frames if s<=float(x['start_s'])<e+.75 and 'VRI-com.android.launcher3/' in x['layer_name']]
  tok={x['display_frame_token'] for x in rows if x['present_type'] in ('Late Present','Early Present','On-time Present')}
  pts=sorted(float(x['start_s'])*1000+float(x['dur_ms']) for x in frames if x['display_frame_token'] in tok and x['layer_name']=='[NULL]' and x['present_type'] in ('Late Present','Early Present','On-time Present'))
  gaps.append(max(y-x for x,y in zip(pts,pts[1:])))
  fps.append((len(pts)-1)*1000/(pts[-1]-pts[0]));data+=rows
 d=sorted(float(x['dur_ms']) for x in data);jank=sum(x['jank_severity_type'] in ['Partial','Full'] for x in data)
 out=dict(tag=tag,jank=jank,n=len(d),pct=round(jank*100/len(d),2),p95=d[math.ceil(.95*len(d))-1],fps=round(stat.median(fps),1),gap=pk(gaps),queue=pk(wait),gpu=pk(run),vm=pk(work),release=mx('waitForBufferRelease'),flush=mx('tc_flush'),upload=mx('uploadHardwareBitmap'))
 print(out,flush=True)
 Path('gpu-p0b01/'+tag+'.stats.json').write_text(json.dumps(out))
for name in sys.argv[1:]:analyze(name)
