"""TWRP, slot A. One vendor transition per invocation, with guarded reversal."""
from gate2 import root,sn,battery,run
import sys,hashlib
old=root.parent/'TB371FC-20261212-LIVE-VERIFY-01'
base=(old/'vendor-m1.img',554713088,'bc0f77cae02a6833f24b3a67092a474c339c2d3dc5996024e9240cc747ef91b2')
power=(root/'pd2/vendor-pwr.img',554713088,'41168d4908910ea56c6a3bf740ad55c779188a3e9f4ce556cd18138977427515')
script=root/'pd2/flash-m1-power.sh'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def gate():
    soc,uv,_=battery('recovery',True)
    if soc<25 or uv<3650000:raise SystemExit("HOLD: power")
    run('shell','test -n "$(getprop ro.twrp.version)" && test "$(getprop ro.boot.verifiedbootstate)" = orange && test -b /dev/block/mapper/vendor_a')
def main(op):
    for path,n,h in [base,power]:
        if path.stat().st_size!=n or sha(path)!=h:raise SystemExit(str(path))
    script.read_text(encoding="ascii")
    if op=='check':
        print('M1 power and rollback host hashes OK')
        return
    src,dst={'apply':(base,power),'rollback':(power,base)}[op]
    gate()
    for local,remote in [(script,'/tmp/flash-m1-power.sh'),(dst[0],'/tmp/vendor-pwr.img')]:
        print(run('push',str(local),remote,timeout=160),flush=True)
        if run('shell','sha256sum '+remote,timeout=40).split()[0]!=sha(local):raise SystemExit('TWRP staging mismatch')
    gate()
    print(run('shell','sh','/tmp/flash-m1-power.sh',str(dst[1]),dst[2],str(src[1]),src[2],timeout=160),flush=True)
    gate()
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('check|apply|rollback')
    main(sys.argv[1])

