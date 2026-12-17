from gate2 import run,root,battery
from collections import Counter,defaultdict
from pathlib import Path
import re,sys
d=root/'music02'/sys.argv[1]
d.mkdir()
battery('device')
def read(cmd,timeout=12):
    return run('shell','set -eu;set -o pipefail;'+cmd,timeout=timeout)
def save(f,out):
    (d/f).open('x',encoding='utf8').write(out+'\n')
save('identity.txt',read('cat /proc/sys/kernel/random/boot_id /proc/uptime;getprop sys.boot_completed;getprop ro.boot.slot_suffix;sha256sum /vendor/apex/com.android.hardware.audio.apex'))
svc=read('getprop |grep -F "]: [restarting]"')
save('restarting.txt',svc)
names=set(re.findall(r'\[init\.svc\.([^\]]+)\]',svc))
rc=read(r"""grep -HnE '^[[:space:]]*service[[:space:]]+' /vendor/etc/init/*.rc /vendor/etc/init/hw/*.rc /system/etc/init/*.rc /system/etc/init/hw/*.rc /system_ext/etc/init/*.rc""")
rows=defaultdict(list)
for line in rc.splitlines():
    m=re.match(r'^([^:]+:\d+):\s*service\s+(\S+)\s+(\S+)',line)
    if m and m[2] in names:rows[m[2]].append((m[3],m[1]))
log=read('logcat -d -b all -t 25000 -v monotonic -s linker:F |grep "CANNOT LINK EXECUTABLE"')
diag={}
for line in log.splitlines():
    m=re.search('CANNOT LINK EXECUTABLE "([^"]+)": (.*)',line)
    if m:diag[m[1]]=m[2]
save('linker.txt','\n'.join(k+' '+v for k,v in sorted(diag.items())))
def reason(p):
    if p in diag:return diag[p]
    return next((v for k,v in diag.items() if k.removeprefix('/system')==p.removeprefix('/system')),'')
allrows=[]
for name in sorted(names):
    if not rows[name]:print('unresolved',name)
    for path,where in rows[name]:allrows.append('\t'.join([name,path,where,reason(path)]))
save('services.tsv','service\tprogram\tdeclaration\tlinker\n'+'\n'.join(allrows))
print(len(names),'services',len(allrows),'declarations',len(diag),'linker errors')
print('unmatched errors',[k for k in diag if not any(reason(line.split('\t')[1])==diag[k] for line in allrows)])

