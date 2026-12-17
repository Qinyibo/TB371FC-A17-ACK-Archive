import csv,json,sys,statistics as st,math,re,collections as co
from pathlib import Path
for n in sys.argv[1:]:
 def rd(t):return list(csv.DictReader(open(n+'-'+t+'.csv',encoding='utf8')))
 def j(t):return [json.loads(l) for l in Path(n+'.'+t).read_text(encoding='utf8').splitlines()]
 c=rd('chain');ev=rd('events');frames=rd('p0frames');cores=rd('cores')
 marks=j('jsonl');votes=j('votes');allf=[];results=[]
 def peak(rows,key):
  return max([float(r[key])/1e6 for r in rows],default=None)
 for (scene,i,a,b,_),(_,samples,after) in zip(marks,votes,strict=True):
  def isin(r):return a<=int(r['ts'])/1e9<b+.75
  ff=[r for r in frames if a<=float(r['start_s'])<b+.75 and 'VRI-com.android.launcher3/' in r['layer_name']]
  allf+=ff
  cc=list(filter(isin,c));ee=list(filter(isin,ev))
  worst=max((f for f in ff if f['jank_severity_type'] in ('Full','Partial')),key=lambda f:float(f['dur_ms']))
  ts=float(worst['start_s'])*1e9;end=ts+float(worst['dur_ms'])*1e6
  chain=[r for r in cc if int(r['ts'])<end and int(r['ts'])+int(r['dur'])>ts]
  with open(n+str(i)+'-cause.csv','w',encoding='utf8',newline='') as out:
   w=csv.writer(out);w.writerow(['start_ms','duration_ms','tid','thread','label'])
   for r in sorted(chain,key=lambda r:-int(r['dur'])):w.writerow([round((int(r['ts'])-ts)/1e6,3),round(int(r['dur'])/1e6,3),r['tid'],r['thread'],r['label']])
  def ma(pat,tid,rows):
   m=peak([r for r in rows if re.search(pat,r['label']) and r['tid']==str(tid)],'dur')
   return round(m,2) if m!=None else '-'
  m={k:ma(k,t,chain) for k,t in [('tc_flush',15823),('drawLayersInternal',15823),('waitForBufferRelease',16438),('DrawFrames',16438),('postAndWait',16363),('binder transaction',16363),('composite',15810)]}
  m['maxFlush']=ma('tc_flush',15823,cc)
  m['maxWait']=ma('waitForBufferRelease',16438,cc)
  m['reGpu']=peak([r for r in ee if r['pid']=='15823' and r['name']=='msm_gpu_submit_retired'],'elapsed')
  m['top_ms']=[round(int(r['ts'])/1e6-a*1000,2) for r in ee if r['pid']=='16363' and r['root']=='2' and r['path']=='/top-app']
  m['min4']=[int(s.split()[5])//1000 for s in samples]
  results.append(dict(i=i,tok=worst['surface_frame_token'],dur=worst['dur_ms'],jank=worst['jank_type'],**m))
 with open(n+'-causes.csv','w',newline='') as out:
  w=csv.DictWriter(out,fieldnames=results[0]);w.writeheader();w.writerows(results)
 def avglo(t,k):
  xx=[r for r in cores if r['thread']==t]
  return round(sum(float(x[k])*float(x['ms']) for x in xx)/sum(float(x['ms']) for x in xx),1)
 ds=sorted(float(r['dur_ms']) for r in allf)
 jj=[r for r in allf if r['jank_severity_type'] in ('Partial','Full')]
 idle=j('idle')[0][0].split()
 print(n,len(jj),len(ds),round(100*len(jj)/len(ds),2),*[ds[math.ceil(len(ds)*p)-1] for p in (.5,.95,.99)],'cores',*['/'.join(str(avglo(t,k)) for k in ('big','mid','little')) for t in ('L','LRenderThread','SF','SFRenderEngine','UI')])
 print('curr',st.median(int(x.split()[-1])//1000 for _,ss,_ in votes for x in ss),'idle',idle[2:13],co.Counter(r['jank_type'] for r in jj).most_common(4))
 print('last second MHz',end=' ')
 b=marks[-1][3]
 for cpu in ['0','4','7']:
  freq=[(int(r['ts'])/1e9,int(r['val'])/1000) for r in ev if r['name']=='cpu_frequency' and r['cpu']==cpu]
  print(round(sum(max(0,min(b+5,u)-max(b+4,t))*v for (t,v),(u,z) in zip(freq,freq[1:]+[(float(frames[-1]['trace_end']),None)]))),end=' ')
 print()
