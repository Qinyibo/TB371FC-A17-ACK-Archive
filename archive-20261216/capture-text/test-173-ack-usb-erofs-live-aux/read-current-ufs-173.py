import base64
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

out = Path(sys.argv[1])
boot_log = Path(sys.argv[2]).read_text(encoding="utf-8")
boot_id = re.search(
    r"(?m)^authenticated Android boot\n([0-9a-f-]{36})$", boot_log
)[1]
adb = ["E:/android-sdk/platform-tools/adb.exe", "-P", "5037", "-s", "TB371FC-LINUX618-DIAG", "shell", "-T", "sh", "-s"]

command = r"""
set -eu
test "$(id -u)" = 0
test "$(cat /proc/sys/kernel/random/boot_id)" = {boot_id}
test "$(getprop ro.adb.secure)" = 1
test "$(getprop sys.boot_completed)" = 1
test "$(cat /sys/block/loop0/loop/backing_file)" = /system.raw
test "$(cat /sys/block/loop1/loop/backing_file)" = /vendor.raw
node=
for entry in /sys/class/block/sd*/uevent; do
    if grep -Fxq PARTNAME={partition} "$entry"; then
        test -z "$node"
        disk=$(dirname "$entry")
        test "$(cat "$disk/ro")" = 1
        node=/dev/block/$(basename "$disk")
    fi
done
test -b "$node"
set -o pipefail
dd if="$node" bs=4096 count={pages} 2>/dev/null | base64
"""
manifest = []
for partition, pages in (("super", 512), ("boot_a", 1), ("vbmeta_a", 16), ("vbmeta_system_a", 16)):
    result = subprocess.run(
        adb, input=command.format(boot_id=boot_id, partition=partition, pages=pages).encode(),
        capture_output=True, timeout=12
    )
    data = base64.b64decode(b"".join(result.stdout.split()), validate=True)
    if result.returncode or len(data) != pages * 4096:
        raise SystemExit(f"{partition}: read-only capture failed, rc={result.returncode}, bytes={len(result.stdout)}")
    path = out / f"173-{partition}-prefix.bin"
    with path.open("xb") as stream:
        stream.write(data)
    manifest.append({"partition": partition, "bytes": len(data),
                     "sha256": hashlib.sha256(data).hexdigest()})
(out / "173-ufs-readback.json").write_text(json.dumps({"boot_id": boot_id, "reads": manifest}, indent=2) + "\n")
print(json.dumps(manifest, indent=2))