import re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[4]))
from gate2 import run
users=re.findall(r'UserInfo\{(\d+):',run('shell','pm list users'))
assert users
pkgs=set()
for user in users:
    pkgs.update(line[8:] for line in run('shell','pm list packages --user '+user).splitlines() if line.startswith('package:'))
lines=run('shell','dumpsys -t 25 package packages | grep -E "^Packages:|^Hidden system packages:|^  Package \\\\[|^    (primary|secondary)CpuAbi="',timeout=35).splitlines()
data={}
key=None
for line in lines:
    if line=='Hidden system packages:':break
    match=re.match(r'^  Package \[([^\]]+)\]',line)
    if match:
        key=match.group(1)
        if key in data:raise SystemExit('duplicate package section')
        data[key]={}
    elif key and 'CpuAbi=' in line:
        k,v=line.strip().split('=',1)
        data[key][k]=v
missing=[n for n in pkgs if 'primaryCpuAbi' not in data.get(n,{})]
print('users',len(users),'installed',len(pkgs),'sections',len(data),'missing',len(missing))
if missing:print('missing summary',len(missing))
result=[]
for name in sorted(pkgs):
    abi=data.get(name,{})
    if abi.get('primaryCpuAbi')=='armeabi-v7a':
        result.append(name)
    if name=='com.android.webview': print('WebView',abi)
print('arm32-primary',len(result),result)
assert 'primaryCpuAbi' in data.get('com.android.webview',{})
