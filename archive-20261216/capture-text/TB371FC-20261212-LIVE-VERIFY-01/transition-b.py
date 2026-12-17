"""From TWRP, deploy only the pinned M1 transition or its exact inverse."""
import hashlib
from pathlib import Path
import subprocess
import sys

OLD = (554713088, 'bc0f77cae02a6833f24b3a67092a474c339c2d3dc5996024e9240cc747ef91b2')
NEW = (554713088, '676545b100b29bca99aea0200ed52b78a7442b7aa9314badc3675b142535e03a')
base = Path(__file__).resolve().parent
adb = ['D:/capture/TB371FC-JELLY-FIX/android-sdk/platform-tools/adb.exe','-s','TB371FC-UNIT-A']
if sys.argv[1:] == ['apply']:
    image = base / 'vendor-m1b.img'
    target, previous = NEW, OLD
elif sys.argv[1:] == ['rollback']:
    image = base / 'vendor-m1.img'
    target, previous = OLD, NEW
else:
    raise SystemExit('Specify apply or rollback')
with image.open('rb') as f:
    if (image.stat().st_size, hashlib.file_digest(f,'sha256').hexdigest()) != target:
        raise SystemExit('Host file mismatch')
script = base/'flash-vendor.sh'
script.read_text(encoding='ascii')
def run(*args):
    subprocess.run(adb + list(args), check=True, timeout=160)
run('shell','test "$(getprop ro.serialno)" = TB371FC-UNIT-A && test "$(getprop ro.boot.slot_suffix)" = _a && test -n "$(getprop ro.twrp.version)" && test -b /dev/block/mapper/vendor_a')
run('push', str(script), '/tmp/flash-vendor.sh')
run('push', str(image), '/tmp/vendor-m1.img')
run('shell','sh','/tmp/flash-vendor.sh',*map(str,target+previous))

