from pathlib import Path
import os,sys,subprocess as sp
q=sys.stdin.read()
p=sp.run([os.environ['TP'],'-Q',q,'../wr01lite.pftrace'],capture_output=True,text=True)
if p.returncode:print(p.stderr[-460:]);sys.exit(p.returncode)
if len(sys.argv)>1:Path(sys.argv[1]).write_text(p.stdout)
else: print(p.stdout[:1900])
