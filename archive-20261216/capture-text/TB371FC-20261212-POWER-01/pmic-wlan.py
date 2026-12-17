from gate2 import run
import re
def shell(cmd): return run('shell',cmd,timeout=15)
rows=shell('cmd wifi list-networks').splitlines()[1:]
scans=shell('cmd wifi list-scan-results').splitlines()[1:]
dump=shell('dumpsys wifi')
print('networks,scan',len(rows),len(scans))
for row in rows:
    fields=row.split()
    if len(fields)<3: continue
    name=fields[1]
    print('Saved: visible bands and RSSI',[(fields[1:3]) for raw in scans if name in raw and len(fields:=raw.split())>=4])
    dump=dump.replace(name,'NET')
for line in dump.splitlines():
    if re.search(r'connectionResult=|mNetworkSelectionEnabled|mWifiEnabled=|mAutoJoinEnabled|[Ll]astNetworkSelectionTime|mScreenOn=|mWifiConnectivityManagerEnabled|mLastScanTime|[Aa]utojoin disabled|did not see any|[Ff]iltered out|no candidates|[Nn]o suitable|No network|No connectable|[Ss]kip.*(selection|scan)|disconnected.*reason=',line):
        print(re.sub(r'([0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}', 'AP',re.sub(r'".*?"','NET',line))[:215])
