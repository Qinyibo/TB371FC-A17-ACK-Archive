"""Validate one uninterrupted interval using process ticks and boot-time logs."""
import csv
import re
import sys
from pathlib import Path
from gate2 import battery,run
path=Path(sys.argv[1])
out=path/'verify'
out.mkdir()
battery('device')
rows=list(csv.DictReader((path/'cpu.csv').open()))
start=float(rows[0]['uptime'])
end=float(rows[-1]['uptime'])
for col in ['hw_pid','system_pid']:
    if len({r[col] for r in rows})!=1:
        raise SystemExit('PID changed: '+col)
if end-start < 120 or max(float(b['uptime'])-float(a['uptime']) for a,b in zip(rows,rows[1:]))>6:
    raise SystemExit('Insufficient coverage')
for k in ['hw_pct','system_pct']:
    v=[float(x[k]) for x in rows]
    print(k,'min/avg/max',min(v),round(sum(v)/len(v),2),max(v))
print('coverage',start,end,end-start,'intervals',len(rows))
state=run('shell','getprop init.svc.tb371fc_qseecomd;getprop init.svc.vendor.fps_hal;cat /proc/uptime')
print(state)
(out/'states.txt').write_text(state)
log=run('shell',"""logcat -b main -b system -b crash -d -v monotonic | grep -iE 'fingerprint|biometrics|HidlToAidlSensorAdapter|qseecomd|fatal exception|FATAL SIGNAL|fps_hal'""",timeout=25)
kern=run('shell',"""dmesg |grep -iE 'fps_hal|qseecomd|fingerprint'""",timeout=12)
def since(log):
    for line in log.splitlines():
        m=re.match(r'^\s*\[?\s*(\d+\.\d+)',line)
        if m and start<=float(m[1])<=end:
            yield line
events=list(since(log))+list(since(kern))
print('matches in window',len(events))
(out/'events.txt').write_text('\n'.join(events),encoding='utf8')
errors=[x for x in events if re.search('HAL not available|not registered|NoSuchElementException|SIGSEGV|exited with status|FATAL SIGNAL|FATAL EXCEPTION',x,re.I)]
print('failures',len(errors))
if state.splitlines()[:2]!=['stopped']*2 or errors or any(float(x[k])>=10 for x in rows for k in ['hw_pct','system_pct']):
    raise SystemExit('Check events or CPU before proceeding')
