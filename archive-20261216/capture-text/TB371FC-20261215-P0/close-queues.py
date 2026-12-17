from pathlib import Path
import csv,json,io,subprocess as sp
tp,=Path.home().glob('.local/share/perfetto/prebuilts/trace_processor_shell-*')
for n in ('p01d','p01r','p01s','p01h','p01j','p01p'):
 q="""select s.ts,s.dur,t.tid,s.name from slice s join thread_track tt on tt.id=s.track_id join thread t using(utid) where t.tid in (577,614,1311) and (s.name='dequeueBuffer' or s.name='waitForBufferRelease' or s.name='dequeueBuffer - FramebufferSurface') order by ts"""
 r=sp.run([tp,'-Q',q,n+'.pftrace'],capture_output=True,text=True,check=True)
 Path('close-'+n+'-queues.csv').write_text(r.stdout)
 data=list(csv.DictReader(io.StringIO(r.stdout)))
 marks=[json.loads(l)[:4] for l in open(n+'.jsonl')]
 for action in sorted(set(m[0] for m in marks)):
  rows=[x for x in data if any(a*1e9<=int(x['ts'])<=(b+.75)*1e9 for g,i,a,b in marks if g==action)]
  print(n,action,end=' ')
  for tid,name in [('577','dequeueBuffer'),('577','dequeueBuffer - FramebufferSurface'),('577','waitForBufferRelease'),('1311','waitForBufferRelease')]:
   d=[int(x['dur'])/1e6 for x in rows if x['tid']==tid and x['name']==name]
   print((len(d),round(max(d),3) if d else '-'),end=' ')
  print()

