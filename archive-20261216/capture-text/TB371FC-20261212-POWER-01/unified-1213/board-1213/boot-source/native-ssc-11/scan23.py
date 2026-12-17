import collections,hashlib,json,re,shlex,subprocess as sp,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[4]))
from gate2 import adb,sn,run
def sh(cmd,timeout=90):
    return run("shell","-T",cmd,timeout=timeout)
def batch(tasks):
    result=[]
    for i in range(0,len(tasks),20):
        block=tasks[i:i+20]
        cmd='set -eu;set -o pipefail;\n'+'\n'.join('echo __PART_%d; '%k + c for k,c in enumerate(block))
        split=re.split('(?m)^__PART_[0-9]+(?:\n|$)',sh(cmd))
        if len(split)!=len(block)+1 or split[0]:raise RuntimeError('bad record count')
        result.extend(v.strip().splitlines() for v in split[1:])
    return result
assert sh("id -u")=="0"
users=re.findall(r'UserInfo\{(\d+):',sh("pm list users"))
assert users==['0'],users
pkgs=sorted(line[8:] for line in sh("pm list packages --user 0").splitlines() if line.startswith("package:"))
assert pkgs and all(re.fullmatch(r'[a-zA-Z0-9_.]+',n) for n in pkgs)
data={}
lines=sh('dumpsys -t 25 package packages |grep -E "^Packages:|^Hidden system packages:|^  Package \\\\[|^    primaryCpuAbi="').splitlines()
name=None
for line in lines:
    if line=='Hidden system packages:':break
    m=re.match(r'^  Package \[([^\]]+)\]',line)
    if m:name=m[1]
    if name and 'primaryCpuAbi=' in line:
        assert name not in data
        data[name]=line.split('=',1)[1]
assert set(pkgs)<=data.keys()
files=batch(['pm path --user 0 '+n for n in pkgs])
apkmap={}
for p,fs in zip(pkgs,files):
    assert all(line.startswith('package:/') for line in fs) and fs,p
    apkmap[p]=[line[len('package:'):] for line in fs]
installed=set(f for fs in apkmap.values() for f in fs)
print("installed",len(pkgs),"apk paths",len(installed),"under data",len([s for s in installed if s.startswith('/data/')]),flush=True)
def find(expr):
    raw=sp.check_output([adb,"-s",sn,"shell","-T",r'find /data -xdev '+expr+' -print0'],timeout=60)
    return [s.decode() for s in raw.split(b'\0') if s]
paths=find(r'-type f -iname "*.apk"')
def norm(p):return '/data/data/'+p[13:] if p.startswith('/data/user/0/') else p
extras=sorted(set(map(norm,paths))-installed)
print("data raw",len(paths),"unique",len(set(map(norm,paths))),"unregistered APK paths",len(extras),flush=True)
def inventory(files):
    # zip directory listing only. Do not extract APK contents to the tablet.
    return batch(['unzip -l '+shlex.quote(f)+r""" | awk 'split($NF,a,"/")==3 && a[1]=="lib" && a[3] ~ /[.]so$/ {seen[a[2]]++} END{for (k in seen)print k,seen[k]}'""" for f in files])
allfiles=sorted(installed)+extras
abimap={}
for f,values in zip(allfiles,inventory(allfiles),strict=True):
    abimap[f]={abi:int(n) for abi,n in (line.split() for line in values)}
def getabi(fs):
    return {abi for f in fs for abi in abimap[f]}
def has32(a):return bool(a&{'armeabi-v7a','armeabi','x86','mips'})
def has64(a):return bool(a&{'arm64-v8a','x86_64','mips64','riscv64'})
abis={p:getabi(fs) for p,fs in apkmap.items()}
q1=[p for p in pkgs if data[p]=='armeabi-v7a' and has64(abis[p])]
q2=[p for p in pkgs if has32(abis[p]) and not has64(abis[p])]
q0=[p for p in pkgs if data[p]=='armeabi-v7a']
ext32=[f for f in extras if has32(getabi([f])) and not has64(getabi([f]))]
print('CATEGORY1',q1,'CATEGORY2',q2,'primary32',q0)
print('WebView',data['com.android.webview'],sorted(abis['com.android.webview']))
print('installed combos',collections.Counter(tuple(sorted(v)) for v in abis.values()))
print('other APK combos',collections.Counter(tuple(sorted(getabi([f]))) for f in extras))
print('unregistered APK 32 only',ext32)
arm=find(r'\( -type d -o -type l \) \( -path "*/oat/arm" -o -path "*/dalvik-cache/arm" \)')
stats={}
for f in sorted(set(norm(s) for s in arm)):
    print('CATEGORY3',f)
    print(sh('set -eu; d='+shlex.quote(f)+';stat -c "%n %F %s %b %B" "$d";du -ks "$d";du -bs "$d";find "$d" -type f -exec stat -c "%n %s %b %B" {} \\;'))
assert pkgs==sorted(line[8:] for line in sh("pm list packages --user 0").splitlines() if line.startswith("package:"))
print('scan complete')
