from gate2 import run,root,adb,sn
import subprocess,hashlib
for mod,digest in [('venus_core','1672ec1ec6a1b7899f91448731e125aa392e2fac'),('venus_dec','14b6ae12a0f127edc2fb7d1bf6fb2d6f625a6edb')]:
    sha=subprocess.check_output([adb,'-s',sn,'exec-out','cat','/sys/module/'+mod+'/notes/.note.gnu.build-id'],timeout=6)
    if sha[16:].hex()!=digest: raise SystemExit("unknown build")
    print(mod,sha[16:].hex())
remote='/dev/tb371fc-venus-session'
local=root/'m4-venus/session'
h='54129b55771310f16eeec5740c3bb4caf44d37a245387f699a8837a049d45bfb'
if hashlib.sha256(local.read_bytes()).hexdigest()!=h: raise SystemExit("probe hash")
run("shell","test ! -e "+remote)
run("push",str(local),remote)
try:
    if run("shell","sha256sum "+remote).split()[0]!=h: raise SystemExit("probe readback")
    result=run("shell","chmod 700 "+remote+" && timeout 18 "+remote,timeout=24)
    print(result)
    (local.parent/"session.log").open("x").write(result+"\n")
    if result.count('close=ok')!=24: raise SystemExit("incomplete")
finally:
    run("shell","rm "+remote)
