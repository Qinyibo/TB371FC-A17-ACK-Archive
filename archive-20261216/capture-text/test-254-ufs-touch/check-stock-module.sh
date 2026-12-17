#!/usr/bin/env bash
set -euo pipefail
d=/mnt/d/capture/test-254-ufs-touch
w=$(cat "$d/work-path")
tree="$w/old/tree"
sed -n '192,275p' "$tree/init"
sha256sum "$tree/bin/nt36523_ts.ko" "$d/nt36523_ts.ko"
modinfo "$tree/bin/nt36523_ts.ko" | grep -E '^(vermagic|depends|firmware|name|alias):'
ls -ld "$tree/lib" "$tree/lib/firmware" "$tree/vendor" || :
(esh=$(command -v fsck.erofs) && "$esh" --help | head -n 18) || :
python3 -B - "$tree/bin/nt36523_ts.ko" <<'PY'
from pathlib import Path
import subprocess, sys
tables=["/var/tmp/tb371fc-222-fbe-quota.kgMWlt/Module.symvers",
        "/var/tmp/tb371fc-251-splash.cqJyne/objects/upper/vmlinux.symvers"]
old,actual=({x[1]: int(x[0],16) for line in Path(p).read_text().splitlines()
             if len(x:=line.split())>=2} for p in tables)
bad=[]
lines=subprocess.check_output(["modprobe","--dump-modversions",sys.argv[1]],text=True).splitlines()
for line in lines:
    crc, sym=line.split()
    if old.get(sym)!=int(crc,16) or actual.get(sym,old.get(sym))!=old.get(sym):
        bad.append((sym,crc,old.get(sym),actual.get(sym)))
print(f"imports={len(lines)} ABI mismatches={len(bad)}")
for x in bad: print(x)
PY
