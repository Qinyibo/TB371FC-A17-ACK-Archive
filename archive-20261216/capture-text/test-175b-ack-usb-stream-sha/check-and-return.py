import re
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

root = Path("D:/capture/test-175b-ack-usb-stream-sha")
aux = root.with_name(root.name + "-live-aux")
end = time.monotonic() + 370
while time.monotonic() < end:
    p = aux / "boot-qualification.txt"
    status = p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""
    if "sys.boot_completed=1" in status and "1073741824" in status:
        break
    time.sleep(1)
else:
    raise SystemExit("175b qualification timed out")
boot = re.search(r"(?m)^authenticated Android boot\n([0-9a-f-]{36})$", status)[1]
port = (aux / "adb-port.txt").read_text().strip()
if port not in {"5037", "5038", "5039"}:
    raise SystemExit("Unexpected ADB port")
base = ["E:/android-sdk/platform-tools/adb.exe", "-P", port, "-s", "TB371FC-LINUX618-DIAG"]
check = f'''set -eu
test "$(cat /proc/sys/kernel/random/boot_id)" = {boot}
test "$(getprop ro.adb.secure)" = 1
test "$(getprop sys.boot_completed)" = 1
test "$(cat /sys/block/loop0/loop/backing_file)" = /system.raw
test "$(cat /sys/block/loop1/loop/backing_file)" = /vendor.raw
'''
snap = r'''
cat /proc/sys/kernel/random/boot_id /proc/uptime
for n in /sys/class/block/mmcblk*; do [ ! -e "$n" ] || printf 'SD_BLOCK=%s\n' "$n"; done
printf 'runtime_kernel='; uname -r
printf 'selinux='; getenforce
printf 'system_server='; pidof system_server
printf 'surfaceflinger='; pidof surfaceflinger
printf 'bootanim='; getprop init.svc.bootanim
dumpsys activity activities | grep -m 2 -E 'topResumedActivity|mResumedActivity' || :
'''
def shell(script):
    return subprocess.run(base + ["shell", "-T", "sh", "-s"],
                          input=script.encode(), capture_output=True, timeout=12)
with (aux / "framework-proof.txt").open("wb") as log:
    for i in range(2):
        result = shell(check + snap)
        log.write(result.stdout + result.stderr)
        result.check_returncode()
        if i == 0:
            time.sleep(10)
(aux / "requested-fastboot-at.txt").write_text(datetime.now(timezone.utc).isoformat() + "\n")
subprocess.run(base + ["reboot", "bootloader"], check=True, timeout=12)

