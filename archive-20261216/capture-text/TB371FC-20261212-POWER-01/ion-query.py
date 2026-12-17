from gate2 import run,root,adb,sn
import subprocess,hashlib
sha=subprocess.check_output([adb,'-s',sn,'exec-out','cat','/sys/module/tb371fc_qseecom_compat/notes/.note.gnu.build-id'],timeout=6)
if sha[16:].hex()!='301ca2fd5cd90b3358d332f903f7bf9d07f6987f': raise SystemExit("unknown build")
remote='/dev/tb371fc-heap-check'
local=root/'m3-memory/heap-check'
h='76c496026e461df0290dfb82795aa4a9731822ab4b858fd189b27fac4e3fb74e'
if hashlib.sha256(local.read_bytes()).hexdigest()!=h: raise SystemExit("probe hash")
run("shell","test ! -e "+remote)
run("push",str(local),remote)
try:
    if run("shell","sha256sum "+remote).split()[0]!=h: raise SystemExit("probe readback")
    result=run("shell","chmod 700 "+remote+" && timeout 5 "+remote)
    print(result)
    (local.parent/"heap-check.log").open("x").write(result+"\n")
finally:
    run("shell","rm "+remote)
