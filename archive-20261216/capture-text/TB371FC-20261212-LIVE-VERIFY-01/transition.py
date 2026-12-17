"""From TWRP, deploy only the pinned M1 transition or its exact inverse."""
import hashlib
from pathlib import Path
import subprocess
import sys

OLD = (561319936, 'f06f4f3c61c025e851fd5816414cb77965f112780fb96c8cc6547633c5a5471c')
NEW = (554713088, 'bc0f77cae02a6833f24b3a67092a474c339c2d3dc5996024e9240cc747ef91b2')
base = Path(__file__).resolve().parent
adb = ['D:/capture/TB371FC-JELLY-FIX/android-sdk/platform-tools/adb.exe','-s','TB371FC-UNIT-A']
if sys.argv[1:] == ['apply']:
    image = base / 'vendor-m1.img'
    target, previous = NEW, OLD
elif sys.argv[1:] == ['rollback']:
    image = base.parent / 'TB371FC-20261211-CODEX-A17-WIFI/vendor_a_RC19h-aidlwifi.img'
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

