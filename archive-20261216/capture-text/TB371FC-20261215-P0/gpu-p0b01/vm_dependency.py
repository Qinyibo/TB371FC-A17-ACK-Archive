from pathlib import Path
import json,sys,math,subprocess as sp,io,csv
tp,=Path.home().glob(".local/share/perfetto/prebuilts/trace_processor_shell-*")
for tag in sys.argv[1:]:
 marks=[json.loads(x) for x in open(tag+'.jsonl')]
 inside=' or '.join(f'(e.ts between {round(m[2]*1e9)} and {round((m[3]+.75)*1e9)})' for m in marks)
 q=f"""select e.ts,e.name,t.tid,p.name as proc,extract_arg(e.arg_set_id,'fence_context') as ctx,extract_arg(e.arg_set_id,'fence_seqno') as seq,extract_arg(e.arg_set_id,'ctx') as depctx,extract_arg(e.arg_set_id,'seqno') as depseq,extract_arg(e.arg_set_id,'name') as ring from ftrace_event e left join thread t using(utid) left join process p using(upid) where e.name glob 'drm_sched_job_*' and ({inside}) order by e.ts"""
 r=sp.run([tp,'-Q',q,tag+'.pftrace'],capture_output=True,text=True,check=True)
 queued={};run={};deps={};done={};cases=[]
 for e in csv.DictReader(io.StringIO(r.stdout)):
  key=e['ctx'],e['seq']
  ev=e['name'].removeprefix('drm_sched_job_')
  if ev=='queue':queued[key]=e
  if ev=='run':run[key]=e
  if ev=='done':done[key]=e
  if ev=='add_dep':deps.setdefault(key,[]).append((e['depctx'],e['depseq']))
 for k,e in queued.items():
  if e['proc']!='com.android.launcher3' or k not in run or e['ring']!='ring0':continue
  start=int(e['ts']);end=int(run[k]['ts'])
  if end-start<6000000:continue
  vm=[d for d in deps.get(k,[]) if d in run and d in done and run[d]['ring']=='msm-vm-bind']
  dur=max([int(done[d]['ts'])-start for d in vm]+[0])
  cases.append([start/1e9,*k,round((end-start)/1e6,3),round(dur/1e6,3),round((end-start-dur)/1e6,3),str(vm)])
 cases.sort(key=lambda row:-row[3])
 with open('gpu-p0b01/'+tag+'-vmdep.csv','w',newline='') as out:
  w=csv.writer(out);w.writerow(['start','ctx','seq','wait_ms','dep_ms','after_ms','vmdeps']);w.writerows(cases)
 print(tag,len(cases),sum(0<=x[5]<.2 for x in cases),cases[:1],flush=True)
