from gate2 import run,root,adb,sn
import hashlib,sys,subprocess
d=root/"m4-venus"
local=d/"c2-pinned"
remote='/dev/tb371fc-c2-01'
name="android.hardware.media.c2-default-service"
run("shell","set -eu; test ! -e "+remote+'; test "$(getprop ro.product.device)" = tb371fc; test "$(getprop ro.boot.slot_suffix)" = _a; test "$(getprop sys.boot_completed)" = 1')
run('shell','mkdir -m 700 '+remote)
try:
    run("push",str(local)+"/.",remote,timeout=35)
    run("push",str(d/"sync-test/probe"),remote+"/probe")
    run("shell","chmod 700 "+remote+"/probe")
    content=run("shell","cd "+remote+" && sha256sum *")
    if {n:h for h,n in (r.split() for r in content.splitlines())}!={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in [*local.iterdir(),d/'sync-test/probe']}: raise SystemExit("hash")
    cmd="cd "+remote+" && chmod 700 "+name+" && LD_LIBRARY_PATH="+remote+":/apex/com.android.i18n/lib64:/apex/com.android.tethering/lib64:/apex/com.android.media.swcodec/lib64:/apex/com.android.art/lib64:/apex/com.android.os.statsd/lib64:/apex/com.android.neuralnetworks/lib64 "+remote+"/probe"
    proc=subprocess.run([adb,'-s',sn,'shell',cmd],capture_output=True,text=True,timeout=12)
    (d/"dlopen-ui.log").open("x").write(proc.stdout+proc.stderr)
    print(proc.returncode,len(proc.stdout.splitlines()),proc.stdout[:330],proc.stderr[:500])
    proc.check_returncode()
finally:
    run("shell","set -eu; cd "+remote+"; rm probe "+" ".join(f.name for f in local.iterdir())+"; cd /dev; rmdir "+remote)
