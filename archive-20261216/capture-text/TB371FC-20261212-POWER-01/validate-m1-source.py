from gate2 import run,battery
import sys
assert __debug__
a,b,c=battery('device',True)
assert a>=25 and b>=3650000
assert run('shell','getprop ro.boot.verifiedbootstate;getprop ro.boot.flash.locked;getprop sys.boot_completed;bootctl is-slot-marked-successful 0').split()==['orange','0','1','1']
for path,n,sha in [('by-name/boot_a',61390848,'affce3b2d7063894cc3ff308b6ca6ca4ba95f91689781ef57e2de179245cede9'),('mapper/vendor_a',int(sys.argv[1]),sys.argv[2])]:
    out=run('shell',f'set -eu;set -o pipefail;head -c {n} /dev/block/{path} |sha256sum',timeout=40)
    print(path,n,out)
    assert out.split()[0]==sha
a,b,c=battery('device',True)
assert a>=25 and b>=3650000