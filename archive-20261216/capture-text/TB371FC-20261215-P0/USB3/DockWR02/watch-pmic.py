"""Observe a single session. Only the previously paired Android TLS transport is eligible."""
from pathlib import Path
import datetime,subprocess,sys,shlex,os
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'Link01'))
import wireless_events as w
pair=w.endpoints(w.call('mdns','services'))
if not pair:raise RuntimeError('Paired TLS not advertised')
guid,addr=pair
devs=w.devices()
link=next(k for k in devs if k==addr or k.split('.')[0]==guid)
ident=w.verify(link,w.identity(w.SERIAL) if w.SERIAL in devs else None)
if len(sys.argv)!=2 or sys.argv[1] not in ("3","30","90","180"):
    raise SystemExit("use 3, 30, 90, or 180 seconds")
seconds=int(sys.argv[1])
where=Path(__file__).resolve().parent
out=where/("pmic-"+datetime.datetime.now().strftime("%Y%m%d-%H%M%S")+".log")
script=(where/"watch-pmic.sh").read_bytes()
if not script.isascii():raise ValueError("script encoding")
with out.open("xb",buffering=0) as fp:
    print("Paired wireless target verified",out.name,flush=True)
    r=subprocess.run([w.ADB,"-s",link,"shell","-T","su 0 sh -s -- "+str(seconds)],input=script,stdout=fp,stderr=subprocess.PIPE,timeout=seconds+20)
if r.returncode:raise RuntimeError(("interrupted; inspect retained events",r.returncode,r.stderr[-200:]))
if w.identity(link)!=ident:raise RuntimeError("Session changed")
lines=out.read_text().splitlines()
if not lines or not lines[0].startswith("READY ") or not lines[-1].startswith("STOP ") or not lines[-1].endswith("rc=0"):
    raise RuntimeError("capture incomplete")
print(lines[0], lines[-1], len(lines))
