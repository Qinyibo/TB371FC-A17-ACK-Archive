#!/usr/bin/env bash
set -euo pipefail
d=/mnt/d/capture/test-254-ufs-touch
base=/mnt/d/capture/test-253-ack-splash-log-primary/test-253.img
mk=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
work=$(mktemp -d /var/tmp/tb371fc-254-touch.XXXXXX)
cd "$work"
printf '%s\n' "$work" > "$d/work-path"
python3 -B "$mk/unpack_bootimg.py" --boot_img "$base" --out old > before.header
mkdir old/tree
gzip -dc old/ramdisk | (cd old/tree; cpio --quiet -idm --no-absolute-filenames)
grep -nE 'firmware|insmod|PANEL_(READY|MODULES_LOADED)|switch_root' old/tree/init
find old/tree -iname '*.ko' -o -iname '*novatek*'
test "$(modinfo -F vermagic "$d/nt36523_ts.ko")" = "$(modinfo -F vermagic old/tree/bin/panel-novatek-nt36523.ko)"
python3 -B - "$d/nt36523_ts.ko" <<'PY'
import pathlib, subprocess, sys
oldpath=pathlib.Path("/var/tmp/tb371fc-222-fbe-quota.kgMWlt/Module.symvers")
actualpath=pathlib.Path("/var/tmp/tb371fc-251-splash.cqJyne/objects/upper/vmlinux.symvers")
def symbols(path):
    return {x[1]: int(x[0], 16) for row in path.read_text().splitlines() if len(x := row.split()) >= 2}
old, actual = symbols(oldpath), symbols(actualpath)
lines=subprocess.check_output(["modprobe", "--dump-modversions", sys.argv[1]], text=True).splitlines()
assert len(lines) == 61, len(lines)
for line in lines:
    crc, symbol=line.split()
    assert old.get(symbol) == int(crc, 16) and actual.get(symbol, old[symbol]) == old[symbol], (symbol, crc, old.get(symbol), actual.get(symbol))
print(f"{len(lines)} import CRCs verified against ACK")
PY
