import subprocess as sp, os, tempfile
from pathlib import Path
prev=Path(os.environ['mem'])
scratch = tempfile.TemporaryDirectory(prefix='tb371fc-ram-check-')
work=Path(scratch.name)
tool=Path(os.environ['p'])/'memory/probe/ram_map.py'
src={k:prev/k for k in ('live.dtb','iomem','meminfo','zones')}
src['boot.log']=Path(os.environ['capture'])/'boot.log'
def run(name,identity,replacement,reason):
    table=src.copy()
    table[identity]=replacement
    proc=sp.run(['python3','-B',tool,table['live.dtb'],table['iomem'],table['meminfo'],'--accounting',table['zones'],table['boot.log']],capture_output=True,text=True)
    if not proc.returncode or reason not in proc.stderr:
        raise AssertionError((name,proc.stdout,proc.stderr))
    print(name,proc.stderr.splitlines()[-1])
def change(name,field,a,b,reason):
    orig=src[field].read_text()
    assert a in orig,a
    target=work/name
    target.write_text(orig.replace(a,b,1))
    run(name,field,target,reason)
change('managed','zones','managed  402100','managed  402101','managed')
change('present','zones','present  506624','present  506625','present')
change('initrd','boot.log','9952K','9956K','initrd size')
change('double-init','boot.log','2880K\nOff','2880K\nFreeing unused kernel memory: 2880K\nOff','duplicate')
change('ramoops','iomem','  9e400000-9e4fffff : reserved','','ramoops not reserved')
change('nested','iomem','  275023000-2750e2fff : reserved','','unreconciled')
change('cma','meminfo','32768 kB','32764 kB','unreconciled')
change('early-reserved','boot.log','692924K reserved','692920K reserved','boot log disagrees')
change('early-free','boot.log','7585104K/','8317952K/','free pages exceed')
change('early-cma','boot.log','32768K cma-reserved','65536K cma-reserved','boot layout differs')
for name,node,address,reason in [('splash','boot-splash@9c000000','9c000000-9e2fffff','missing 35 MiB'),('guard','high-memory-guard@1d3000000','1d3000000-1d7ffffff','missing high guard')]:
    fdt=work/(name+'.dtb')
    fdt.write_bytes(src['live.dtb'].read_bytes())
    sp.run(['fdtput','-r',fdt,'/reserved-memory/'+node],check=True)
    io=src['iomem'].read_text()
    assert address+' : reserved' in io
    iomem=work/(name+'.iomem')
    iomem.write_text(io.replace(address+' : reserved',address+' : System RAM'))
    proc=sp.run(['python3','-B',tool,fdt,iomem,src['meminfo']],text=True,capture_output=True)
    assert proc.returncode and reason in proc.stderr,proc.stderr
    print(name,proc.stderr.splitlines()[-1])
