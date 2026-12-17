import csv,statistics as st
from pathlib import Path
p=Path(__file__).resolve().parent/'usb-quiet'
rows=list(csv.DictReader((p/'metrics.csv').open()))
def col(name):
    return [float(r[name]) for r in rows if r[name]!='NA']
def stat(key):
    a=col(key)
    print(key,a[0],a[-1],min(a),max(a),round(st.mean(a),3))
u=col('uptime')
print('count, duration, max gap',len(rows),u[-1]-u[0],max(b-a for a,b in zip(u,u[1:])))
for k in ['mm8013.capacity','mm8013.voltage_now','mm8013.charge_now','mm8013.current_now','mm8013.temp','framework.level:','framework.status:','hwservicemanager','system_server']:
    stat(k)
for k in ('mm8013.status','brightness','pm8150b-usb-observed.online','smb1396-cp.online'):
    print(k,set(r[k] for r in rows))
print('charge state mismatches',sum(r['mm8013.status']!='Charging' or r['framework.status:']!='2' for r in rows))
print('unavailable', [k for k in ['charge_type','input_suspend','charging_enabled','input_current_limit'] if all(v=='NA' for r in rows for n,v in r.items() if n.endswith('.'+k))])
print('gauge vs Android voltage gap max/mV',max(abs(float(r['mm8013.voltage_now'])/1000-float(r['framework.voltage:'])) for r in rows))
print('median voltage first/last minute',st.median(col('mm8013.voltage_now')[:12]),st.median(col('mm8013.voltage_now')[-12:]))
