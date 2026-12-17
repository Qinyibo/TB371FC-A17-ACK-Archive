import csv,sys,json,statistics as st,math
from pathlib import Path
for n in sys.argv[1:]:
 def read(s):return list(csv.DictReader(open(n+'-'+s+'.csv')))
 marks=[json.loads(l)[:4] for l in open(n+'.jsonl')]
 frames=read('p0frames');lat=read('latency');chain=read('chain')
 assert len(marks)==9 and float(frames[0]['trace_start'])<=marks[0][2] and float(frames[-1]['trace_end'])>=marks[-1][3]+.75
 for g in ('open','up','down'):
  fps=[]; f=[]; wait=[]
  for scene,i,t,e in marks:
   if scene!=g:continue
   rows=[x for x in frames if t<=float(x['start_s'])<e+.75 and 'VRI-com.android.launcher3/' in x['layer_name']]
   wait.extend(int(x['dur'])/1e6 for x in chain if x['tid']=='1308' and x['label']=='waitForBufferRelease' and t<=int(x['ts'])/1e9<e+.75)
   f.extend(rows)
   tok={r['display_frame_token'] for r in rows if r['present_type'] in ('Late Present','Early Present','On-time Present')}
   ts=sorted(float(r['start_s'])+float(r['dur_ms'])/1000 for r in frames if r['layer_name']=='[NULL]' and r['display_frame_token'] in tok and r['present_type'] in ('Late Present','Early Present','On-time Present'))
   fps.append(round((len(ts)-1)/(ts[-1]-ts[0]),1))
  j=sum(x['jank_severity_type'] in ('Partial','Full') for x in f)
  l=sorted(float(x['toPresent']) for x in lat if x['scene']==g)
  def pct(q):return round(l[math.ceil(q*len(l))-1],2)
  print(n,g,f'{j}/{len(f)}',round(100*j/len(f),2),st.median(fps),len(l),pct(.5),pct(.95),len(wait),round(max(wait),3) if wait else '-')
 idle=json.loads(Path(n+'.idle').read_text())[0].split()
 print(n,'idle',idle[2:7],idle[10:12])

