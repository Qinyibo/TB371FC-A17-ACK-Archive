#!/usr/bin/env bash
set -euo pipefail
w=/var/tmp/tb371fc-rc12-power.zQUa4W
python3 - "$w/dtb" <<'PY'
import pathlib, struct, sys
p=pathlib.Path(sys.argv[1])
b=p.read_bytes()
print("total_length", len(b))
pos=0
while True:
    pos=b.find(b"\xd0\x0d\xfe\xed", pos)
    if pos<0:
        break
    n=struct.unpack_from(">I", b, pos+4)[0]
    if 40<=n<=len(b)-pos:
        print("possible_fdt", pos, n)
        (p.parent/f"base-{pos}.dtb").write_bytes(b[pos:pos+n])
    pos += 4
PY
for f in "$w"/base-*.dtb; do
  printf '%s\n' "$f"
  fdtget -l "$f" /soc@0/spmi@c440000
done