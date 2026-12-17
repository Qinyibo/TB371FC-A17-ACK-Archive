#!/usr/bin/env python3
"""Compile the diagnostic core.o in a scratch directory, leaving ACK untouched."""
from pathlib import Path
import hashlib, re, shlex, subprocess, tempfile
base=Path('/var/tmp/ack-61865-build')
src=base/'src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a'
out=base/'out'
rel=Path('drivers/usb/dwc3/core.c')
p=Path('/mnt/d/capture/test-281-native-fast-persistent/dot-github-handoff/checkout/tools/ack-workflow/ufs-native-281/usb-r2/diagnostic-gadget-resume-result.patch')
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
with tempfile.TemporaryDirectory(prefix='tb371fc-pm-core-check-') as td:
 work=Path(td)
 target=work/rel
 target.parent.mkdir(parents=True)
 target.write_bytes((src/rel).read_bytes())
 before=sha(src/rel); fixed=out/'drivers/usb/dwc3/core.o'; orig_object=sha(fixed)
 subprocess.run(['git','apply','--check',str(p)],cwd=work,check=True)
 subprocess.run(['git','apply',str(p)],cwd=work,check=True)
 cache=(out/'drivers/usb/dwc3/.core.o.cmd').read_text().splitlines()[0]
 prefix='savedcmd_drivers/usb/dwc3/core.o := '
 if not cache.startswith(prefix): raise ValueError('unexpected cmd cache')
 cmd=shlex.split(cache[len(prefix):])
 assert cmd[0]=='clang' and cmd.count('-o')==1 and cmd.count(str(src/rel))==1
 assert not set(cmd)&{';','&&','||','>','|' }
 cmd[0]='/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin/clang'
 obj=work/'core.diag.o'
 cmd[cmd.index('-o')+1]=str(obj)
 for i,arg in enumerate(cmd):
  if arg.startswith('-Wp,-MMD,'):
   cmd[i]='-Wp,-MMD,'+str(work/'core.diag.d')
  elif arg==str(src/rel):
   cmd[i]=str(target)
 cmd[1:1]=['-iquote',str((src/rel).parent)]
 subprocess.run(cmd,cwd=out,check=True)
 assert sha(src/rel)==before and sha(fixed)==orig_object
 assert b'gadget resume reconnect failed' in obj.read_bytes()
 print('diagnostic ARM64 object compiled:',obj.stat().st_size,'bytes; sha256',sha(obj))
 print('source and existing object unchanged; isolated build only')
