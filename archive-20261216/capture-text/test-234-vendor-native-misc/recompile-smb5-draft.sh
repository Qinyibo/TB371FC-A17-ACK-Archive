#!/bin/bash
set -euo pipefail
w=/var/tmp/tb371fc-smb5-compile.BBLjPm
root=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
! mountpoint -q "$w/source"
mount -t overlay overlay -o "lowerdir=$root,upperdir=$w/upper,workdir=$w/work" "$w/source"
trap 'umount "$w/source"' EXIT
python3 -B - "$w/source/drivers/power/supply/qcom_smbx.c" <<'PY'
from pathlib import Path
import re
import sys

path = Path(sys.argv[1])
original = path.read_text()
if "define USBIN_CMD_IL" in original or "define USBIN_SUSPEND_BIT" in original:
    raise SystemExit("USB input definitions already exist")
where = re.search(r"(?m)^#define CMD_APSD[ \t]+0x341$", original)
if where is None:
    raise SystemExit("Expected SMB5 USB input command-register block")
definitions = "#define USBIN_CMD_IL\t\t\t\t\t0x340\n#define USBIN_SUSPEND_BIT\t\t\t\tBIT(0)\n\n"
path.write_text(original[:where.start()] + definitions + original[where.start():])
PY
make -C "$w/source" O="$w/out" ARCH=arm64 LLVM=1 -j4 \
    drivers/power/supply/power_supply_core.o drivers/power/supply/qcom_smbx.o
for obj in power_supply_core qcom_smbx; do
    file "$w/out/drivers/power/supply/$obj.o"
    sha256sum "$w/out/drivers/power/supply/$obj.o"
done
