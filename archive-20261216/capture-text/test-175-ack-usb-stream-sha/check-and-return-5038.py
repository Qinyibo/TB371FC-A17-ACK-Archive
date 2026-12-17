import hashlib
import re
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

root = Path("D:/capture/test-175-ack-usb-stream-sha")
aux = root.with_name(root.name + "-live-aux")
end = time.monotonic() + 270
while time.monotonic() < end:
    p = aux / "board-readonly.txt"
    status = p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""
    if re.search(r"(?m)^metadata /dev/block/sd", status):
        break
    time.sleep(1)
else:
    raise SystemExit("Waiting for 175 board read-only proof timed out")
boot = status.splitlines()[0].strip()
if not re.fullmatch(r"[0-9a-f-]{36}", boot):
    raise SystemExit("Unexpected boot ID")
base = ["E:/android-sdk/platform-tools/adb.exe", "-P", "5038", "-s", "TB371FC-LINUX618-DIAG"]
path = "/data/local/tmp/tb371fc-test175/busybox"
blob = root / "busybox"
digest = hashlib.sha256(blob.read_bytes()).hexdigest()
identity = f'''set -eu
test "$(cat /proc/sys/kernel/random/boot_id)" = {boot}
test "$(getprop ro.adb.secure)" = 1
test "$(cat /sys/block/loop2/loop/backing_file)" = /data.raw
'''
def shell(script, timeout):
    return subprocess.run(base + ["shell", "-T", "sh", "-s"], input=script.encode(),
                          capture_output=True, timeout=timeout)
p = shell(identity + "mkdir -p /data/local/tmp/tb371fc-test175\n", 8)
p.check_returncode()
subprocess.run([*base, "push", str(blob), path], check=True, timeout=15)
p = shell(identity + f'''
bb={path}
trap 'rm -f "$bb"' EXIT
chmod 0700 "$bb"
test "$(sha256sum "$bb" | cut -d " " -f 1)" = {digest}
if "$bb" sh -c 'set -o pipefail || exit 2; false | true'; then exit 3; else test "$?" = 1; fi
echo busybox_pipefail_rc=1
test -c /dev/full
if "$bb" sh -c 'set -o pipefail || exit 2; "$1" dd if=/dev/zero bs=4096 count=1 2>/dev/null | "$1" tee /dev/full | "$1" sha256sum >/dev/null' probe "$bb"; then exit 4; else test "$?" = 1; fi
echo busybox_tee_write_error_rc=1
test "$(cat /sys/block/loop0/ro)" = 1
test "$(cat /sys/block/loop0/loop/backing_file)" = /system.raw
set -- $("$bb" sha256sum /dev/block/loop0)
echo "mounted_system_sha256=$1"
test "$1" = 95c67d3bc20dfccf430e9f8dd869547a56966e1a35bdc19fdc3c60d38498fc21
''', 65)
(aux / "stream-integrity.txt").write_bytes(p.stdout + p.stderr)
print(p.stdout.decode(errors="replace"), end="")
p.check_returncode()
p = shell(identity + "mkdir -p /data/local/tmp/tb371fc-test175\n", 8)
p.check_returncode()
(aux / "requested-fastboot-at.txt").write_text(datetime.now(timezone.utc).isoformat() + "\n")
subprocess.run(base + ["reboot", "bootloader"], check=True, timeout=12)

