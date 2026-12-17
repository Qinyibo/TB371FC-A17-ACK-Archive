import hashlib
from pathlib import Path
import struct
import sys

source = Path(sys.argv[1])
dest = Path(sys.argv[2])
old = source.read_bytes()
assert len(old) == 100663296 and old[:8] == b"ANDROID!"
assert hashlib.sha256(old).hexdigest() == "256aa23b0225a96e43dcdb6d265586feda934b546a3fb3796ca3283cd83fcdef"
assert struct.unpack_from("<I", old, 40)[0] == 2
header_args = old[64:576].split(b"\0", 1)[0]
needle = b" panic=10 "
assert header_args.count(needle) == 1
changed_at = 64 + header_args.index(needle) + len(needle) - 2
new = bytearray(old)
assert new[changed_at] == ord("0")
new[changed_at] = ord("9")
assert old[:changed_at] == new[:changed_at] and old[changed_at + 1:] == new[changed_at + 1:]
with dest.open("xb") as out:
    out.write(new)
digest = hashlib.sha256(new).hexdigest()
assert hashlib.sha256(dest.read_bytes()).hexdigest() == digest
dest.with_name("SHA256SUMS").write_text(f"{digest}  {dest.name}\n", encoding="ascii")
print(f"sha256={digest}, one byte at {changed_at}: panic=10 -> panic=19")