from pathlib import Path
import csv,sys,statistics as st,json,math,collections as co
def read(s):return list(csv.DictReader(open(n+'-'+s+'.csv',encoding='utf8')))
def j(s):return [json.loads(x) for x in Path(n+'.'+s).read_text(encoding='utf8').splitlines()]
def pct(x,k):
 a=sorted(x);return round(a[math.ceil(k*len(a)/100)-1],3)
def fmt(a):return '/'.join(str(pct(a,p)) for p in (50,95,99))
def freq(cpu,l,end):
 h=[(int(r['ts'])/1e9,int(r['val'])/1000) for r in ev if r['name']=='cpu_frequency' and r['cpu']==cpu]
 assert h[0][0]<l and float(ff[-1]['trace_end'])>end
 return round(sum(max(0,min(end,u)-max(l,t))*v for (t,v),(u,_) in zip(h,h[1:]+[(float(ff[-1]['trace_end']),None)]))/(end-l))
for n in sys.argv[1:]:
 marks=j('jsonl'); ff=read('p0frames');chain=read('chain');ev=read('events');cpu=read('cores')
 details=[]
 def per(i):
  def inside(t):return any((not i or i==k) and a<=t<b+.75 for _,k,a,b,h in marks)
  frames=[r for r in ff if inside(float(r['start_s']))]
  cx=[r for r in chain if inside(int(r['ts'])/1e9)]
  layers=[r for r in frames if 'VRI-com.android.launcher3/' in r['layer_name']]
  sf=[r for r in frames if r['layer_name']=='[NULL]']
  commits={r['label'].split()[1]:r for r in cx if r['label'].startswith('commit ') and r['tid']==sfid}
  times=[(float(commits[r['label'].split()[1]]['dur'])+float(r['dur']))/1e6 for r in cx if r['label'].startswith('composite ') and r['label'].split()[1] in commits and r['tid']==sfid]
  def peak(s):
   a=[int(r['dur'])/1e6 for r in cx if r['label']==s]
   return round(max(a),3) if a else '—'
  def cores(t):
   a=[r for r in cpu if r['thread']==t and (not i or int(r['i'])==i)]
   if not a:return '—'
   return '/'.join(str(round(sum(float(r['ms'])*float(r[x]) for r in a)/sum(float(r['ms']) for r in a),1)) for x in ['big','mid','little'])
  z=sum(r['jank_severity_type'] in ('Full','Partial') for r in layers)
  return dict(n=n,i=i,j=z,total=len(layers),pct=round(100*z/len(layers),2),lat=fmt([float(r['dur_ms']) for r in layers]),flush=peak('tc_flush'),wait=peak('waitForBufferRelease'),pairs=len(times),over=sum(d>5.944444 for d in times),cost=fmt(times),stuff=sum('SurfaceFlinger Stuffing' in r['jank_type'] for r in sf),sf=len(sf),L=cores('L'),RT=cores('LRenderThread'),SF=cores('SF'),RE=cores('SFRenderEngine'))
 sfid=str(next(r['tid'] for r in chain if r['thread']=='surfaceflinger' and r['label'].startswith('composite ')))
 rows=[per(i) for i in range(4)]
 with open(n+'-r2.csv','w',newline='',encoding='utf8') as out:
  w=csv.DictWriter(out,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
 print(*rows[0].values())
 v=j('idle')[0][0].split();_,_,a,b,_=marks[-1]
 assert v[2:7]==['0.00','0.00','300000','710400','844800'] and v[10:12]==['305000000']*2,v
 u=[s.split() for i,ss,after in j('votes') for s in ss]
 assert all(x[2:4]==['30.00','0.00'] for x in u)
 val=[n,round(float(v[0])-b,2),'/'.join(str(freq(c,a,b+.45)) for c in '047'),'/'.join(str(freq(c,b+4,b+5)) for c in '047'),round(max(int(x[11]) for x in u)/1e6),int(v[11])//1000000,st.median(int(x[-1])//1000 for x in u),int(v[12])//1000,int(v[-1])/10]
 Path(n+'-r2idle.json').write_text(json.dumps(val))
 print(*val)
