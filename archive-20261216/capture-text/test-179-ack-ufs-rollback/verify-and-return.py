import hashlib
import os
import re
import shlex
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

aux = Path(sys.argv[1])
out = aux.with_name(aux.name.removesuffix("-live-aux"))
expected = "69d0d33d3b2fc9fe95674693f4d5f51140fcb51e0ca4072018d8e7600ad32a65"
deadline = time.monotonic() + 380
while time.monotonic() < deadline:
    qualification = aux / "boot-qualification.txt"
    lines = qualification.read_text(encoding="utf-8") if qualification.is_file() else ""
    if "sys.boot_completed=1" in lines and "1073741824" in lines:
        break
    time.sleep(1)
else:
    raise SystemExit("179 did not reach authenticated Android")
boot = re.search(r"(?m)^authenticated Android boot\n([0-9a-f-]{36})$", lines)[1]
port = (aux / "adb-port.txt").read_text().strip()
if port not in {"5037", "5038", "5039"}:
    raise SystemExit("Unexpected ADB port")
adb = ["E:/android-sdk/platform-tools/adb.exe", "-P", port, "-s", "TB371FC-LINUX618-DIAG"]
identity = f'''
set -eu
test "$(id -u)" = 0
test "$(cat /proc/sys/kernel/random/boot_id)" = {boot}
test "$(getprop ro.adb.secure)" = 1
test "$(getprop sys.boot_completed)" = 1
test "$(cat /sys/block/loop0/loop/backing_file)" = /system.raw
test "$(cat /sys/block/loop1/loop/backing_file)" = /vendor.raw
'''
guard = r'''
set -o pipefail
super=
for entry in /sys/class/block/sd*/uevent; do
    if grep -Fxq PARTNAME=super "$entry"; then
        test -z "$super"
        disk=$(dirname "$entry")
        test "$(cat "$disk/ro")" = 1
        super=/dev/block/$(basename "$disk")
    fi
done
test -b "$super"
test "$(blockdev --getsize64 "$super")" = 12884901888
prefix=$(dd if="$super" bs=4096 count=512 2>/dev/null | sha256sum)
set -- $prefix
test "$1" = e997550814fc5ecca347a97930d953152a8fa97d8b050411166044008c66c4df
'''
def shell(script, timeout=15):
    return subprocess.run(adb + ["shell", "-T", "sh", "-s"],
                          input=script.encode(), capture_output=True, timeout=timeout, check=True)
def raw(parts, count, stdout=None, timeout=15):
    command = identity + guard + f'\nexec dd if="$super" bs=4096 skip={parts} count={count} 2>/dev/null\n'
    return subprocess.run(adb + ["exec-out", "sh -c " + shlex.quote(command)],
                          stdout=stdout or subprocess.PIPE, stderr=subprocess.PIPE,
                          timeout=timeout, check=True)
with (aux / "ufs-live-probe.txt").open("x", encoding="utf-8", buffering=1) as log:
    def note(line):
        print(line, file=log)
        print(line, flush=True)

    note(f"boot_id={boot}")
    try:
        raw_sample = raw(0, 1).stdout
        known = Path("D:/capture/test-173-ack-usb-erofs-live-aux/173-super-prefix.bin").read_bytes()[:4096]
        if raw_sample != known:
            raise ValueError(f"Raw ADB sample differs: {len(raw_sample)} bytes")
        note("4096-byte raw ADB sample matched the 173 binary readback")
        local = out / "vendor_a-v192.raw"
        partial = local.with_suffix(".raw.part")
        started = time.monotonic()
        if not local.exists():
            with partial.open("xb") as output:
                raw(2924544, 219663, stdout=output, timeout=65)
                output.flush()
                os.fsync(output.fileno())
            path = partial
        else:
            path = local
        with path.open("rb") as source:
            digest = hashlib.file_digest(source, "sha256").hexdigest()
        length = path.stat().st_size
        if (length, digest) != (899739648, expected):
            raise ValueError(f"Backup verification failed: {length} {digest}")
        if path == partial:
            partial.rename(local)
        note(f"vendor_a backup: {length} {digest} {local}, {time.monotonic()-started:.2f}s")
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        note(f"vendor_a backup failed: {exc}")

    digest_cmd = r'''
for entry in 'odm_a 256 3696' 'product_a 4096 4096' 'system_ext_a 2433024 491520' 'system_a 8192 2424832'; do
    set -- $entry
    name=$1
    result=$(dd if="$super" bs=4096 skip="$2" count="$3" 2>/dev/null | sha256sum)
    set -- $result
    printf '%s %s\n' "$name" "$1"
done
'''
    try:
        response = shell(identity + guard + digest_cmd, timeout=115)
        for line in response.stdout.decode().splitlines():
            note(line)
    except (OSError, subprocess.SubprocessError) as exc:
        note(f"Partition digest failed: {exc}")

shell(identity)
(aux / "requested-fastboot-at.txt").write_text(datetime.now(timezone.utc).isoformat() + "\n")
subprocess.run(adb + ["reboot", "bootloader"], check=True, timeout=10)

