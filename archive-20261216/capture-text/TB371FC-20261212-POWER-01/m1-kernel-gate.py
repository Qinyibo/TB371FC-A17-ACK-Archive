from gate2 import adb, sn, run, root, battery
from pathlib import Path
import sys, subprocess as sp, re, hashlib, time, json
work=root/'m1-btf-01'
fb=['D:/TB371FC/platform-tools/fastboot.exe','-s',sn]
def fast(*args):
    proc=sp.run(fb+list(args),capture_output=True,text=True,timeout=45)
    out=proc.stderr+proc.stdout
    if proc.returncode or 'FAILED' in out:
        sys.exit(out)
    return out
def require(condition,reason):
    if not condition:
        raise SystemExit(reason)
def fastcheck():
    text=fast('getvar','all')
    expected={'unlocked':'yes','battery-soc-ok':'yes','current-slot':'a','slot-unbootable:a':'no','slot-successful:a':'yes','serialno':sn,'product':'spinel','is-userspace':'no','slot-retry-count:a':'6'}
    rows={}
    for key in [*expected,'battery-voltage','partition-size:boot_a']:
        value,=re.findall(r'^(?:\(bootloader\) )'+re.escape(key)+r':\s*(\S+)',text,re.M)
        rows[key]=value
        if key in expected:
            require(value==expected[key],(key,value))
        elif key=='battery-voltage':
            require(int(value)>=3650,(key,value))
        else:
            require(int(value,16)==100663296,(key,value))
    print(rows,flush=True)
    return rows
def check_power():
    s,v,c=battery('device')
    require(s>=10 and v>=3650000,'power gate')
    token=run('shell','getprop sys.boot_completed;getprop ro.boot.flash.locked;getprop ro.boot.slot_suffix;bootctl is-slot-marked-successful 0;cat /sys/class/typec/port0/power_operation_mode /sys/class/power_supply/smb1396-cp/online')
    print(repr(token))
    require(token.split()==['1','0','_a','1','default','0'],'device state')
    return (s,v,c)
def check_file(path,size,digest,node=None):
    require(path.stat().st_size==size,'size '+str(path))
    with path.open('rb') as stream:
        require(hashlib.file_digest(stream,'sha256').hexdigest()==digest,'local hash '+str(path))
    if node:
        actual=run('shell',f'set -eu;set -o pipefail;head -c {size} /dev/block/{node} | sha256sum',timeout=45)
        require(actual.split()[0]==digest,actual)
    print(path.name,size,digest,node,flush=True)
if __name__=='__main__':
    op,tag,digest,size=sys.argv[1:]
    require(tag in ['native122','perfetto122','static01'],'unknown stage')
    marker=work/(tag+'-checked.json')
    if tag=='native122':
        base=root/'boot-control/boot-a17-early-ufs.img'
        prev='affce3b2d7063894cc3ff308b6ca6ca4ba95f91689781ef57e2de179245cede9'
        n=61390848
    elif tag=='static01':
        work=root/'m1-pmic-01'
        marker=work/(tag+'-checked.json')
        base=root/'m1-btf-01'/'boot-perfetto122.img'
        prev='37f146cb316808ccfc0203c012e9436870b27e96d67a4fd298001152593d047e'
        n=64135168
        require(digest=='7211dae63149ade9271575734043c5f294eb93188b48d006f6f3d16d3b6d7191' and int(size)==64135168,'unexpected static DT')
    else:
        base=work/'boot-native122.img'
        accepted=json.loads((work/'native122-accepted.json').read_text())
        prev=accepted['sha256']
        n=accepted['bytes']
    candidate=work/('boot-'+tag+'.img')
    size=int(size)
    require(0<size<=100663296,'capacity')
    device=op in ('check','bootloader')
    if device:
        check_power()
    check_file(base,n,prev,'by-name/boot_a' if device else None)
    check_file(root/'m1-svc-audit/vendor-thermal01.img',558559232,'95fe73ba0b760c0c28838802835d71960699fd67dc3c49e2e083d021c3e28ab7','mapper/vendor_a' if device else None)
    check_file(candidate,size,digest)
    if device:
        s,v,c=check_power()
        if op=='bootloader':
            with marker.open('x') as f:
                json.dump(dict(sha256=digest,bytes=size,soc=s,voltage=v,when=time.time()),f)
            run('reboot','bootloader')
    elif op in ['fb','flash']:
        state=json.loads(marker.read_text())
        require(state['sha256']==digest and state['bytes']==size,'mismatch')
        require(0<=time.time()-state['when']<180,'stale device gate')
        meta=fastcheck()
        if op=='flash':
            with (work/(tag+'-flash.txt')).open('x') as f:
                print(meta,file=f,flush=True)
                result=fast('flash','boot_a',str(candidate))
                print(result,file=f)
                print(result)
                require(result.count('OKAY')>=2,'missing confirmation')
    else:
        sys.exit('bad command')
