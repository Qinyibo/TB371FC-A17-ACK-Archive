from pathlib import Path as P
import csv,os,re
import subprocess as sp
from hashlib import sha256
src=P('mm8013.c').read_text()
a=P(os.environ['a'])
k=P(os.environ['k'])
out=P(os.environ['out45'])
def extract(s,pattern):
    m=re.search(pattern,s,re.S)
    if not m: raise ValueError(pattern)
    return m[0]
def func(name):
    return extract(src,r'static int mm8013_'+name+r'\([^{}]+?\n\{.*?\n\}')
decl=extract((k/'include/linux/power_supply.h').read_text(),r'enum \{\n\s+POWER_SUPPLY_STATUS_UNKNOWN = 0,.*?\n\};')
aidl=(a/'hardware/interfaces/health/aidl/android/hardware/health/BatteryStatus.aidl').read_text()
status=extract(aidl,r'enum BatteryStatus \{.*?\n\}').replace("enum BatteryStatus","enum class BatteryStatus")+';'
flags='\n'.join(line for line in src.splitlines() if '#define MM8013_FLAG_' in line)
table=','.join('case POWER_SUPPLY_STATUS_'+x+':return BatteryStatus::'+x+';' for x in ('UNKNOWN','FULL','NOT_CHARGING','DISCHARGING','CHARGING')).replace(';,',';')
header='#include <cstdint>\nusing s16=int16_t;\nusing u32=uint32_t;\n#define BIT(n) (1u<<(n))\n'
P('flow.h').write_text('\n'.join([header,flags,decl,status,func('current_ua'),func('charge_status'),'static BatteryStatus to_aidl(int s){switch(s){'+table+'} std::abort();}']))
data=P(os.environ['p'])/'power/diagnostics/M1-power-attach.csv'
rows=list(csv.DictReader(data.open()))
assert len(rows)==203
with open('samples','w') as stream:
    for row in rows:
        ua=int(row['ua'])
        assert ua%1000==0 and row['status'] in ('Charging','Discharging')
        assert row['online'] in ('0','1')
        print(row['uptime'],row['online'],-ua//1000,row['android_status'],file=stream)
    sample=(out/'fuel-1.log').read_text()
    assert '0a: 0100\n14: 0000\n2c: 003d' in sample and 'USB powered: true' in sample
    print('24324.65',1,0,2,file=stream)
print('Known USB trace',sha256(data.read_bytes()).hexdigest())
print(len(rows),'USB samples, charge change uAh',int(rows[-1]['uah'])-int(rows[0]['uah']))
print('Inferred signed current from old driver, FC and CHG_INH not logged for historical samples.')
for line in open('samples'):
    if len(line.split())!=4:raise ValueError(line)
