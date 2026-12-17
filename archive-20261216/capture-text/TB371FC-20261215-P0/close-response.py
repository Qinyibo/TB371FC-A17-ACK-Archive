from pathlib import Path
import csv,json,subprocess as sp,statistics as st
tp,=Path.home().glob('.local/share/perfetto/prebuilts/trace_processor_shell-*')
for n in ['cacheh','cachej','cacher','caches']:
 r=sp.run([tp,'-Q',"""select s.ts,s.name from slice s join thread_track tt on s.track_id=tt.id join thread t using(utid) where t.name='InputDispatcher' and (s.name glob 'publishMotionEvent*swipe-up*action=MOVE*' or s.name glob 'publishKeyEvent*DOWN*') order by s.ts""",n+'.pftrace'],capture_output=True,check=True,text=True)
 events=list(csv.DictReader(r.stdout.splitlines()))
 f=list(csv.DictReader(open(n+'-p0frames.csv')))
 sf={r['display_frame_token']:float(r['start_s'])+float(r['dur_ms'])/1000 for r in f if r['layer_name']=='[NULL]' and r['present_type'] in ('Late Present','Early Present','On-time Present')}
 app=[(float(r['start_s']),sf[r['display_frame_token']]) for r in f if 'VRI-com.android.launcher3/' in r['layer_name'] and r['display_frame_token'] in sf and r['present_type'] in ('Late Present','Early Present','On-time Present')]
 samples=[]
 for line in open(n+'.jsonl'):
  g,i,a,b,h=json.loads(line)
  x=[int(r['ts'])/1e9 for r in events if a<=int(r['ts'])/1e9<=b+.03 and ('publishKey' in r['name'])==(n=='cacher')]
  if not x:continue
  start=min(x)
  shown=[v for t,v in app if start<=t<=b+.75]
  if shown:samples.append(round((min(shown)-start)*1000,2))
 print(n,len(events),samples)
 Path(n+'-first.json').write_text(json.dumps(samples))

