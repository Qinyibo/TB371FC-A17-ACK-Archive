import json,csv,os,collections as c,math,time,subprocess as sp
from pathlib import Path
sdir=Path(os.environ['C'])
def analyze(n,mode):
 rows=list(csv.DictReader((sdir/(n+'-p0frames.csv')).open()))
 tests=[j[:4] for j in map(json.loads,(sdir/(n+'.jsonl')).read_text().splitlines()) if j[0]==mode and j[1]>0]
 assert len(tests)==3
 f=[r for r in rows if 'VRI-com.android.launcher3/' in r['layer_name'] and any(a<=float(r['start_s'])<b+.75 for _,i,a,b in tests)]
 assert len(set((r['proc'],r['layer_name'],r['surface_frame_token']) for r in f))==len(f)
 d=sorted(float(r['dur_ms']) for r in f)
 j=[r for r in f if r['jank_severity_type'] in ['Full','Partial']]
 print(n,len(j),len(f),*[d[math.ceil(p*len(d))-1] for p in [.5,.95,.99]],'app-on-time among jank',sum(r['on_time_finish']=='1' for r in j),'dropped',sum(r['present_type']=='Dropped Frame' for r in f))
 print(dict(c.Counter(r['jank_type'] for r in j)))
 if mode=='switch':
  for r in sorted(j,key=lambda r:-float(r['dur_ms']))[:5]:
   print('top',r['display_frame_token'],r['surface_frame_token'],r['dur_ms'],r['jank_type'])
  vals=[int(r['display_frame_token']) for r in j]
  tp,=Path.home().glob('.local/share/perfetto/prebuilts/trace_processor_shell-*')
  sql="""SELECT a.display_frame_token, a.present_type,a.jank_type,a.on_time_finish, round(a.dur/1e6,3) AS duration_ms FROM actual_frame_timeline_slice a JOIN process p USING(upid) WHERE p.name='/system/bin/surfaceflinger' AND a.display_frame_token IN ("""+','.join(map(str,vals))+""") ORDER BY a.ts;"""
  q=sp.run([tp,'-Q',sql,sdir/(n+'.pftrace')],capture_output=True,check=True,text=True)
  (Path('records.csv')).write_text(q.stdout)
  print('SF matched',len(q.stdout.splitlines())-1)
for n in ['p04fresh','p04liver','p04warm','p04lives']:
 analyze(n,'switch' if n=='p04lives' else 'recents')
