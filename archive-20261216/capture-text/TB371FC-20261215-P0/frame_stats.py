import csv,json,statistics as stat,collections as co,math,sys
from pathlib import Path
base=sys.argv[1]
marks=[json.loads(x)[:4] for x in Path(base+'.jsonl').read_text().splitlines()]
rows=list(csv.DictReader(open(base+'-frames.csv',encoding='utf8')))
bounds=(float(rows[0]['trace_start']),float(rows[-1]['trace_end']))
print('trace data',bounds)
types={'page':'VRI-com.android.launcher3/','recents':'VRI-com.android.launcher3/','backhome':'VRI-com.android.launcher3/','shade':'VRI-NotificationShade','settings':'VRI-com.android.settings/'}
if any(row[0]=='landscape' for row in marks):
 types={'landscape':types['page'],'page':types['page']}
if any(row[0]=='web' for row in marks):
 pkg=json.loads(Path(base+'.state').read_text())[0]['app']
 types={'web':'VRI-'+pkg+'/'}
for group,layer in types.items():
 spans=[(t,e+0.75) for scene,i,t,e in marks if i>0 and scene==group]
 if not spans:continue
 if not all(t>=bounds[0] and e<=bounds[1] for t,e in spans):
  print(group,'OUTSIDE')
  continue
 subset=[r for r in rows if any(t<=float(r['start_s'])<e for t,e in spans)]
 for typ in (layer,'[NULL]'):
  frames=[r for r in subset if typ in r['layer_name']]
  if not frames: print(group,typ,'no frames');continue
  durations=sorted(float(r['dur_ms']) for r in frames)
  n=len(frames)
  metrics=[durations[math.ceil(p*n/100)-1] for p in (50,95,99)]
  delays=co.Counter(r['jank_type'] for r in frames)
  severity=co.Counter(r['jank_severity_type'] for r in frames)
  run=worst=0
  span=None
  for r in frames:
   s=next(t for t,e in spans if t<=float(r['start_s'])<e)
   if s!=span:run=0
   span=s
   run=run+1 if r['jank_severity_type'] in ('Partial','Full') else 0
   worst=max(worst,run)
  print(group,typ,n,metrics,round((severity['Full']+severity['Partial'])*100/n,2),worst,dict(severity),delays.most_common(3))
