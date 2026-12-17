from paths import run,identity,b20,w24,v23,b49,v25,check,here,v
from pathlib import Path
import sys,hashlib,tempfile
Path(__file__).read_text(encoding='ascii')
stage,op=sys.argv[1:]
from paths import v50
from paths import v51
from paths import v53
from paths import v54
from paths import v55
from paths import v56
from paths import v57
from paths import v58
from paths import b59
from paths import v59
from paths import v60
boot,previous,candidate={'abi':(b20,w24,v23),'profile':(b49,v23,v25),'undo-profile':(b49,v25,v23),'health':(b49,v25,v50),'undo-health':(b49,v50,v25),'power':(b49,v50,v51),'undo-power':(b49,v51,v50),'memory':(b49,v51,v53),'undo-memory':(b49,v53,v51),'venus':(b49,v53,v54),'undo-venus':(b49,v54,v53),'venus-enc':(b49,v54,v55),'undo-venus-enc':(b49,v55,v54),'venus-enc2':(b49,v55,v56),'undo-venus-enc2':(b49,v56,v55),'venus-enc3':(b49,v56,v57),'undo-venus-enc3':(b49,v57,v56),'venus-enc4':(b49,v57,v58),'undo-venus-enc4':(b49,v58,v57),'venus-enc5':(b49,v58,v59),'undo-venus-enc5':(b49,v59,v58),'venus-p010':(b59,v59,v60),'undo-venus-p010':(b59,v60,v59)}[stage]
v.gate()
identity(boot,previous)
check(*candidate)
name='/tmp/vendor-pwr.img'
script='/tmp/flash-m1-power.sh'
def remote(file):
    return run('shell','sha256sum '+file,timeout=20).split()[0]
if op=='stage':
    run('push',str(v.script),script,timeout=10)
if remote(script)!=v.sha(v.script):raise SystemExit('TWRP script mismatch')
if op=='stage':
    length=int(run("shell",'set -eu; if test -e '+name+'; then test -f '+name+'; test ! -L '+name+'; wc -c < '+name+'; else echo 0; fi'))
    step=4*1024*1024
    if not (0<=length<=candidate[1]) or (length!=candidate[1] and length%step):raise SystemExit('partial block')
    with candidate[0].open('rb') as f, tempfile.TemporaryDirectory(dir=here) as d:
        if length and remote(name)!=hashlib.sha256(f.read(length)).hexdigest():raise SystemExit('wrong prefix')
        block=Path(d)/'chunk'
        while length<candidate[1]:
            data=f.read(step)
            if not data:raise SystemExit('short file')
            block.write_bytes(data)
            part='/tmp/tb371fc-48.part'
            run('push','-Z',str(block),part,timeout=22)
            if remote(part)!=hashlib.sha256(data).hexdigest():raise SystemExit('bad chunk')
            run('shell',f'set -eu; cat {part} >> {name};test "$(wc -c < {name})" -eq {length+len(data)};rm {part}')
            length+=len(data)
            print('verified staged bytes',length,flush=True)
elif op!='apply':raise SystemExit('invalid operation')
if remote(name)!=candidate[2]:raise SystemExit('assembled digest mismatch')
print('TWRP complete file',candidate[1],candidate[2],flush=True)
if op=='apply':
    v.gate()
    print(run('shell','sh',script,str(candidate[1]),candidate[2],str(previous[1]),previous[2],timeout=60),flush=True)
    identity(boot,candidate)
print('DONE-48',op)
