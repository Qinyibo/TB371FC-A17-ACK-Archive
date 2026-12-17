from pathlib import Path
import subprocess as sp,sys,re,hashlib
fb=['D:/TB371FC/platform-tools/fastboot.exe','-s','TB371FC-UNIT-A']
def run(*args):
    r=sp.run([*fb,*args],capture_output=True,timeout=50,text=True)
    out=r.stderr+r.stdout
    if r.returncode:
        print(out)
        r.check_returncode()
    return out
assert __debug__ and sys.argv[1] in ('verify','flash')
v=run('getvar','all')
expected={'unlocked':'yes','battery-soc-ok':'yes','current-slot':'a','slot-unbootable:a':'no','slot-successful:a':'yes','serialno':'TB371FC-UNIT-A','product':'spinel','is-userspace':'no','slot-retry-count:a':'6'}
rows=[]
for key in [*expected,'battery-voltage','partition-size:boot_a']:
    val,=re.findall(r'^\(bootloader\) '+re.escape(key)+r':\s*(\S+)',v,re.M)
    rows.append(key+'='+val)
    print(rows[-1])
    if key in expected: assert val==expected[key]
    elif key=='battery-voltage': assert int(val)>=3650
    else: assert int(val,16)==100663296
p=Path('boot-control/boot-a17-early-ufs.img')
assert p.stat().st_size==61390848 and hashlib.sha256(p.read_bytes()).hexdigest()=='affce3b2d7063894cc3ff308b6ca6ca4ba95f91689781ef57e2de179245cede9'
if sys.argv[1]=='flash':
    with Path('boot-control/ufs-flash.txt').open('x') as f:
        print(*rows,sep='\n',file=f,flush=True)
        out=run('flash','boot_a',str(p))
        print(out)
        print(out,file=f)
        assert out.count('OKAY')>=2 and 'FAILED' not in out
