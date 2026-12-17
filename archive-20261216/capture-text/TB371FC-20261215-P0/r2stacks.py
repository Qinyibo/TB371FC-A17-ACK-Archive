import re,csv,sys,collections as co
from pathlib import Path
n=sys.argv[1]
data=[]
for s in Path(n+'.stacks').read_text(encoding='utf8').split('sample:\n')[1:]:
 t=int(re.search('time: (\\d+)',s)[1]);tid=int(re.search('thread_id: (\\d+)',s)[1])
 data.append((t,tid,re.findall('symbol: ([^\\n]+)',s)))
out=[]
for row in sorted([r for r in csv.DictReader(open(n+'-chain.csv')) if r['label']=='tc_flush' and r['tid']=='15823'],key=lambda r:-int(r['dur'])):
 t=int(row['ts']);d=int(row['dur'])
 if d<3000000:break
 a=[(tid,st) for x,tid,st in data if t<=x<t+d]
 r=[st for tid,st in a if tid==15823]
 cnt=co.Counter(sym for st in r for sym in set(st))
 tops=co.Counter(st[0] for st in r)
 out.append([t,round(d/1e6,2),len(r),dict(co.Counter(tid for tid,st in a)),dict(tops),dict(cnt.most_common(28)),r])
print(len(data),len(out))
for t,d,num,tids,tops,cnt,r in out[:5]:
 print(t,d,num,tids,list(tops.items())[:6])
for st in out[0][-1][::12]:print(' > '.join(st[:14])[:450])
import json
Path(n+'-flush.json').write_text(json.dumps(out,indent=1))
