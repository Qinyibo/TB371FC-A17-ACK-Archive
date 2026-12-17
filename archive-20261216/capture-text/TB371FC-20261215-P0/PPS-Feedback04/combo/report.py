import csv,collections
a=collections.defaultdict(list)
for x in csv.DictReader(open('ticks.csv')): a[x['scenario']].append(x)
assert len(a)==8
for k,l in a.items():
 print(k,len(l),'positive after 2',sum(int(v['delta_req_mV'])>0 for v in l[2:]),'starts',l[-1]['start_count'],'end',l[-1]['state'],l[-1]['req_mV'])
