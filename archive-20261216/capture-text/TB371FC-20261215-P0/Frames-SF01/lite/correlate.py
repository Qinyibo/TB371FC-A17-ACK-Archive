import csv,collections as c,statistics as st,bisect
def read(n):return list(csv.DictReader(open(n+'.csv')))
def index(items,attr):
 d=c.defaultdict(list)
 for i in items:d[attr(i)].append(i)
 return {k:v[0] for k,v in d.items() if len(v)==1}
sl=read('sf')
s=index(sl,lambda r:r['id'])
binder=index(read('br'),lambda r:r['txid'])
reply=index([r for r in sl if r['tid']=='370' and r['name']=='binder reply'],lambda r:r['ts'])
cr=read('cr')
key=lambda i:(i['ctx'],i['seq'])
f1=index([x for x in cr if x['name']=='dma_fence_init' and x['utid']=='213'],key)
f2=index([x for x in cr if x['name']=='dma_fence_signaled'],key)
exp=index(read('exp'),lambda i:i['token'])
act=index([r for r in read('launchrows') if r['pid']=='586'],lambda i:i['token'])
windows=[(5237.83,5238.8),(5239.02,5240.01),(5240.24,5241.23)]
ap=[x for x in read('launchrows') if x['pid']=='1231' and any(a<=int(x['ts'])/1e9<b for a,b in windows)]
tokens={x['token'] for x in ap}
assert len(ap)==len(tokens)==342
rows=[]
for call in sl:
 if call['name']!='binder transaction' or call['dest']!='370' or int(call['dur'])<=0:continue
 r=call; via=False
 while r['parent_id'] in s:
  r=s[r['parent_id']]
  if r['name']=='HwcPresentDisplay 0':via=True
 if not via or not r['name'].startswith('composite ') or int(r['dur'])<0:continue
 tok=r['name'].split()[-1]
 if tok not in tokens or tok not in act or tok not in exp:continue
 recv=binder.get(call['txid'])
 if not recv or recv['ts'] not in reply:continue
 b=reply[recv['ts']];b0=int(b['ts']);b1=b0+int(b['dur'])
 if not int(call['ts'])<=b0<b1<=int(call['ts'])+int(call['dur']):continue
 ids=[k for k,x in f1.items() if b0<=int(x['ts'])<b1]
 if len(ids)!=1 or ids[0] not in f2:continue
 k=ids[0];x=int(f1[k]['ts']);y=int(f2[k]['ts']);goal=int(exp[tok]['target'])
 if y<x:continue
 rows.append((tok,act[tok]['jank_type'],act[tok]['present_type'],call['txid'],k[0],k[1],round((goal-x)/1e6,3),round((y-goal)/1e6,3),round((b1-b0)/1e6,3)))
assert len({x[0] for x in rows})==len(rows)
with open('frame-fence.csv','w') as f:
 w=csv.writer(f);w.writerow(['token','jank','present','binder','context','seqno','target_minus_init_ms','signal_minus_target_ms','binder_service_ms']);w.writerows(rows)
print('unique matching chains',len(rows),len(tokens))
print('unpaired late',sum(act[t]['present_type']=='Late Present' for t in tokens-{r[0] for r in rows}))
for typ in ['Display HAL','SurfaceFlinger GPU Deadline Missed','None','SurfaceFlinger Stuffing']:
 a=[r for r in rows if r[1]==typ]
 if a:print(typ,len(a),'median lead, lag, ipc',*[st.median(r[i] for r in a) for i in (6,7,8)])
