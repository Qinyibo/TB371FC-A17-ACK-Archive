import csv,collections as c,math
a=list(csv.DictReader(open('launchrows.csv')))
sf={r['token']:r for r in a if r['pid']=='586' and r['token']!='0'}
for s,e in [(4804.79,4805.78),(4805.92,4806.86),(4806.99,4807.96),(4804.79,4807.96)]:
 r=[x for x in a if s<=int(x['ts'])/1e9<e and x['pid']=='1231']
 tokens={x['token'] for x in r if x['token']!='0'}
 linked=[sf[x] for x in tokens if x in sf]
 print(s,len(r),len(set(i['stk'] for i in r)),len(tokens),len(linked),'jank',sum(x['sev'] in ('Full','Partial') for x in r),'drops',sum(x['present_type']=='Dropped Frame' for x in r))
 print('sf',c.Counter(x['present_type'] for x in linked),c.Counter(x['jank_type'] for x in linked if x['present_type']=='Late Present'))
 print('dropsSF',sum(x['present_type']=='Dropped Frame' for x in a if x['pid']=='586' and s<=int(x['ts'])/1e9<e))
