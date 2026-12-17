import csv,re,math,statistics as st,collections as co,json
from pathlib import Path
def pct(x,p):return round(sorted(x)[math.ceil(len(x)*p/100)-1],2)
for n in ['rap','rbp','r3base','r3b']:
 marks=[json.loads(x)[:4] for x in open(n+'.jsonl')]
 rows=list(csv.DictReader(open(n+'-lat.csv')))
 f=list(csv.DictReader(open(n+'-p0frames.csv')))
 sf={r['display_frame_token']:r for r in f if r['layer_name']=='[NULL]' and r['present_type'] in ('Late Present','Early Present','On-time Present')}
 app={r['surface_frame_token']:r['display_frame_token'] for r in f if 'VRI-com.android.launcher3/' in r['layer_name'] and r['display_frame_token'] in sf and r['present_type'] in ('Late Present','Early Present','On-time Present')}
 rt={r['label'].split()[1]:int(r['ts']) for r in rows if r['label'].startswith('DrawFrames ')}
 pub={};inp={};vs={};redo={}
 for r in rows:
  s=r['label'];t=int(r['ts'])
  if s.startswith('prepareDispatch'):key=s.split('id=')[-1].rstrip(')')
  if s.startswith('publishMotionEvent') and 'action=MOVE' in s:pub[key]=t
  if re.fullmatch('Choreographer#doFrame [0-9]+',s):
   token=s.split()[1];vs[token]=(t,t+int(r['dur']))
  if s.startswith('Choreographer#doFrame - resynced to '):redo[token]=s.split()[4]
  if s.startswith('deliverInputEvent') and s.split('id=')[-1] in pub:
   p=pub[s.split('id=')[-1]]
   if 'token' in locals() and token in vs and vs[token][0]<=t<=vs[token][1]:inp[token]=(p,t,s.split('id=')[-1])
 out=[]
 for token,(p,deliver,id) in inp.items():
  v=redo.get(token,token)
  if v not in app or v not in rt:continue
  a=vs[token][0];q=rt[v];d=sf[app[v]];z=float(d['start_s'])*1e9;end=z+float(d['dur_ms'])*1e6
  if not p<=deliver<=q<=z<=end:continue
  for g,i,start,b in marks:
   if start*1e9<=p<(b+.05)*1e9:out.append([g,i,id,v,app[v],*map(lambda t:round((t-p)/1e6,3),[a,deliver,q,z,end])])
 with open(n+'-latency.csv','w',newline='') as o:
  w=csv.writer(o);w.writerow(['scene','i','id','surface','display','toFrame','toDeliver','toRT','toSF','toPresent']);w.writerows(out)
 for g in sorted(set(r[0] for r in out)):
  vals=[r[5:] for r in out if r[0]==g]
  print(n,g,len(vals),[pct(x,50) for x in zip(*vals)],pct([x[-1] for x in vals],95))
 print('matched',len(inp),len(pub))
