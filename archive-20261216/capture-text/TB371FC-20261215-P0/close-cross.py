from pathlib import Path
import csv,json,statistics as st,sys
for n in sys.argv[1:]:
 f=list(csv.DictReader(open(n+'-p0frames.csv')))
 marks=[json.loads(x)[:4] for x in open(n+'.jsonl')]
 assert len(marks)==3 and float(f[0]['trace_start'])<=marks[0][2] and float(f[-1]['trace_end'])>=marks[-1][3]+.75
 fps=[];rows=[]
 for g,i,a,b in marks:
  r=[x for x in f if a<=float(x['start_s'])<b+.75 and 'VRI-com.android.launcher3/' in x['layer_name']]
  rows+=r
  tokens={x['display_frame_token'] for x in r if x['present_type'] in ('Late Present','Early Present','On-time Present')}
  ts=sorted(float(x['start_s'])+float(x['dur_ms'])/1000 for x in f if x['layer_name']=='[NULL]' and x['display_frame_token'] in tokens and x['present_type'] in ('Late Present','Early Present','On-time Present'))
  fps.append(round((len(ts)-1)/(ts[-1]-ts[0]),1))
 j=sum(x['jank_severity_type'] in ('Partial','Full') for x in rows)
 print(n,g,f'{j}/{len(rows)}',round(j*100/len(rows),2),st.median(fps),json.loads(Path(n+'.idle').read_text())[0].split()[2:7])
