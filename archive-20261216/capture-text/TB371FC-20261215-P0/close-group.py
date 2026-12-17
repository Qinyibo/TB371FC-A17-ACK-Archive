import sys
import json,csv,statistics as st,math,collections as co
from pathlib import Path
allrows=[]
for n in sys.argv[1:]:
 def read(t):return list(csv.DictReader(open(n+'-'+t+'.csv')))
 marks=[json.loads(s) for s in open(n+'.jsonl')]
 ff=read('p0frames');ev=read('events');cc=read('chain')
 rt,reid=('20276','19670') if n.startswith('r3c') else ('1311','614')
 for g in dict.fromkeys(r[0] for r in marks):
  f=[];sub=[];ch=[];fps=[];gaps=[]
  for scene,i,t,e,_ in marks:
   if g!=scene:continue
   rows=[x for x in ff if t<=float(x['start_s'])<e+.75 and 'VRI-com.android.launcher3/' in x['layer_name']]
   f.extend(rows);sub.extend(x for x in ev if t<=int(x['ts'])/1e9<e+.75 and x['name']=='msm_gpu_submit_retired')
   ch.extend(x for x in cc if t<=int(x['ts'])/1e9<e+.75)
   tok={r['display_frame_token'] for r in rows if r['present_type'] in ('Late Present','Early Present','On-time Present')}
   ts=sorted(float(r['start_s'])+float(r['dur_ms'])/1000 for r in ff if r['layer_name']=='[NULL]' and r['display_frame_token'] in tok and r['present_type'] in ('Late Present','Early Present','On-time Present'))
   fps.append(round((len(ts)-1)/(ts[-1]-ts[0]),1));gaps.append(round(max(v-u for u,v in zip(ts,ts[1:]))*1000,2))
  dur=sorted(float(x['dur_ms']) for x in f);z=[x for x in f if x['jank_severity_type'] in ('Partial','Full')]
  def peak(l):
   if not l:return '—'
   return round(max(l)/1e6,3)
  def gpu(tid):return [int(x['elapsed']) for x in sub if x['pid']==tid]
  def cost(s):return peak([int(x['dur']) for x in ch if x['label'].startswith(s)])
  row=[n,g,len(z),len(f),round(len(z)*100/len(f),2),'/'.join(str(dur[math.ceil(len(f)*p/100)-1]) for p in (50,95,99)),st.median(fps),max(gaps),peak(gpu(rt)),sum(t>1e9/int(n[4:]) for t in gpu(rt)),peak(gpu(reid)),cost('tc_flush'),cost('waitForBufferRelease'),cost('postAndWait'),cost('DrawFrames'),dict(co.Counter(x['jank_type'] for x in z))]
  print(*row[:15]);allrows.append(row)
with open('close-groups.csv','w',newline='',encoding='utf8') as out:
 w=csv.writer(out);w.writerow('group action jank n percent p_ms presented_fps longest_gap rtGPU rtOver sfGPU flush wait post draw types'.split());w.writerows(allrows)

