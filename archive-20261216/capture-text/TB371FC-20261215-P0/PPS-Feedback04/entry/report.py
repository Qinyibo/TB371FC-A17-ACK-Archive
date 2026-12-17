import csv,collections
x=list(csv.DictReader(open('ticks.csv')))
assert len(x)==559
for r in x:
 if r['scenario'] in ['idle','starting'] and r['tick']=='1':print(r['scenario'],'OV',r['ov'],'ILIM',r['ilim'],r['state'],r['req_mV'],r['start_count'])
 if r['scenario']=='invalid_cached_low':print('low',r['tick'],r['state'],r['req_mV'],r['delta_req_mV'])
for k in sorted(set(i['scenario'] for i in x if 'again' in i['scenario'] or 'timeout' in i['scenario'])):
 a=[int(r['tick']) for r in x if r['scenario']==k and r['start_count']!='0']
 print(k, 'first_start',min(a) if a else 'none')
