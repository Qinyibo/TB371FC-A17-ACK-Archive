import csv,collections as c,statistics as st
def get(name):return list(csv.DictReader(open(name+".csv")))
frames=get('timeline')
geo=get('geom')
tokens={int(v['token']):v for v in get('token')}
for lid,leash,start in [(676,668,3910744286110),(698,693,3914806800796)]:
 end=start+250000000
 r=[i for i in geo if int(i['layer_id'])==lid and i['is_visible']=='1' and start<=int(i['ts'])<end]
 geom=[(int(i['ts']),float(i['r'])-float(i['x']), (float(i['x'])+float(i['r']))/2,(float(i['y'])+float(i['b']))/2) for i in r]
 pair=max(zip(geom,geom[1:]),key=lambda p:p[1][1]-p[0][1])
 print('SETTINGS',lid,'first visible since transition start ms',round((geom[0][0]-start)/1e6,2),'max width delta',pair)
 sf=[v for v in frames if int(v['proc'])==586 and start<=int(v['ts'])<end]
 print('SF',len(sf), c.Counter(v['present_type'] for v in sf), c.Counter(v['jank_type'] for v in sf))
 def actual(v):return (int(v['ts'])+int(v['dur']))/1e6
 p=sorted(set(actual(v) for v in sf if v['present_type'] in ('On-time Present','Early Present','Late Present')))
 print('present count',len(p),'max gap',round(max(b-a for a,b in zip(p,p[1:])),3))
 counted=[v for v in sf if int(v['display_frame_token'])>0]
 printk=[tokens.get(int(v['display_frame_token'])) for v in counted]
 print('joined',sum(1 for v in printk if v),'of',len(counted),'GPU missed composite dur_ms',[(a['display_frame_token'],round(int(b['dur'])/1e6,2),b['present_all'])for a,b in zip(counted,printk) if b and 'GPU Deadline' in a['jank_type']])
 print('app',c.Counter(i['jank_type'] for i in frames if int(i['proc'])==1231 and start<=int(i['ts'])<end and i['kind'].startswith('TX - ')))
