import subprocess, hashlib, gzip
from pathlib import Path
root=Path(__file__).resolve().parent
def query(cmd):
    return subprocess.check_output([r"D:/capture/TB371FC-JELLY-FIX/android-sdk/platform-tools/adb.exe","-s","TB371FC-UNIT-A","exec-out",cmd],timeout=10)
def identity():
    assert query('cat /proc/sys/kernel/random/boot_id').strip()==b"e6685a1e-6bb1-4990-ba84-d12f71deb861"
    assert query("getprop sys.boot_completed").strip()==b"1"
    assert gzip.decompress(query("cat /proc/config.gz"))==(root/"running.config").read_bytes()
identity()
import struct
expected={line.split()[0] for line in (root/'proc-modules.txt').read_text().splitlines()}
rows=query("""while read -r name rest; do echo "$name $(od -An -tx1 -v /sys/module/$name/notes/.note.gnu.build-id|tr -d ' \\n')"; done </proc/modules""")
found={}
for line in rows.decode().splitlines():
    name,raw=line.split()
    blob=bytes.fromhex(raw)
    length,desc,kind=struct.unpack("<III",blob[:12])
    assert (length,kind,blob[12:16])==(4,3,b"GNU\0") and len(blob)==desc+16
    found[name]=blob[16:].hex()
assert set(found)==expected
identity()
with (root/'live-buildids.tsv').open("x") as f:
    for name in sorted(found):
        print(name,found[name],sep="\t",file=f)
print(len(found))