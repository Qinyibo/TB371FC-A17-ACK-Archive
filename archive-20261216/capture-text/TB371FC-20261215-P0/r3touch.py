from p0device import *
n=sys.argv[1]
cfg=base64.b64encode(Path('r3touch.pb').read_bytes()).decode()
with open(n+'.b64','xb') as out:
 p=sp.Popen(adb+['shell','-T','set -o pipefail; echo '+cfg+' | base64 -d | perfetto -c - --notify-fd 2 -o - | base64'],stdout=out,stderr=sp.PIPE)
 while True:
  c=p.stderr.read(1)
  if c==b'\0':break
  if not c:raise RuntimeError('trace failed')
 print('ready',flush=True)
 q=sp.run(adb+['shell','-T','su 0 timeout 18 getevent -lt /dev/input/event3 | grep BTN_TOUCH'],capture_output=True)
 Path(n+'.touch').write_bytes(q.stdout)
 print(q.returncode,len(q.stdout))
 check(p.wait(timeout=25)==0,p.stderr.read())
with open(n+'.b64','rb') as src,open(n+'.pftrace','xb') as dst:base64.decode(src,dst)
