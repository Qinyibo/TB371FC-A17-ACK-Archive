import json,csv,statistics as st
from collections import defaultdict
B=defaultdict(list)
for name in ['q85a-144','q95-144','q85b-144','q95b-144','q85c-144','q95c-144']:
 f=list(csv.DictReader(open(name+'-frames.csv')))
 group=name[:3]
 for l in open(name+'.jsonl'):
  action,i,t,_=json.loads(l)
  rows=[x for x in f if 'NotificationShade' in x['layer_name'] and 0<=int(x['ts'])/1e9-float(t)<1]
  bad=sum(x['sev'] in ('Partial','Full') for x in rows)
  tokens=set(x['token'] for x in rows if x['present_type'] in ('Early Present','Late Present','On-time Present'))
  pts=sorted((int(x['ts'])+int(x['dur']))/1e6 for x in f if x['token'] in tokens and x['layer_name']=='[NULL]' and x['present_type'] in ('Early Present','Late Present','On-time Present'))
  starts=[int(x['ts'])/1e6 for x in rows if x['token'] in tokens]
  d=[y-x for x,y in zip(pts,pts[1:])]
  for key in (group, (group,action),name):
   B[key].append((bad,len(rows),len(d),sum(g>10 for g in d),sum(g>17 for g in d),pts[0]-1000*float(t),pts[0]-min(starts),max(d)))
for k,records in B.items():
 a,b,c,d,e,u,v,w=zip(*records)
 print(k,'jank',sum(a),sum(b),round(100*sum(a)/sum(b),2),'gap10',sum(d),sum(c),round(100*sum(d)/sum(c),2),'gap17',sum(e),'first_from_cmd',round(st.median(u),1),'first_from_app',round(st.median(v),1),'max_gap',round(max(w),2))
