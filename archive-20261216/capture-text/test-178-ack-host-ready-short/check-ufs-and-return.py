import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

aux = Path(sys.argv[1])
end = time.monotonic() + 385
while time.monotonic() < end:
    p = aux / "boot-qualification.txt"
    status = p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""
    if "sys.boot_completed=1" in status and "1073741824" in status:
        break
    time.sleep(1)
else:
    raise SystemExit("Android qualification timed out")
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
record = r'''
cat /proc/sys/kernel/random/boot_id /proc/uptime
printf 'zygote='; pidof zygote64
printf 'system_server='; pidof system_server
printf 'surfaceflinger='; pidof surfaceflinger
printf 'bootanim='; getprop init.svc.bootanim
printf 'boot_completed='; getprop sys.boot_completed
for f in /sys/class/block/mmcblk*; do [ ! -e "$f" ] || printf 'SD_NODE=%s\n' "$f"; done
for f in /sys/class/drm/card0-DSI-1/{status,modes} /sys/class/backlight/panel0-backlight/actual_brightness; do
    printf '%s: ' "$f"; head -n 1 "$f"
done
dmesg | grep -E 'releasing delayed DSI probe|data-ready|NBD_DISCONNECT' || :
logcat -d -b events -v monotonic -s boot_progress_start boot_progress_system_run boot_progress_pms_start boot_progress_pms_ready boot_progress_ams_ready boot_progress_enable_screen wm_boot_animation_done || :
logcat -d -b main -b system -v monotonic -s drmhwc:I SystemServerTiming:V |
    grep -E 'Attaching pipeline.*DSI-1|WaitForDisplay|StartDisplayManager|StartPersistentDataBlock' | head -40 || :
dumpsys activity activities | awk '/topResumedActivity|mResumedActivity/ && !seen++' || :
'''
def shell(script):
    return subprocess.run(base + ["shell", "-T", "sh", "-s"], input=script.encode(),
                          capture_output=True, timeout=16)
p = shell(check + record)
(aux / "android-timeline.txt").write_bytes(p.stdout + p.stderr)
print(p.stdout.decode(errors="replace"), end="")
p.check_returncode()
probe = r'''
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
set -o pipefail
prefix=$(dd if="$super" bs=4096 count=512 2>/dev/null | sha256sum)
set -- $prefix
echo "super_prefix_sha256=$1"
test "$1" = e997550814fc5ecca347a97930d953152a8fa97d8b050411166044008c66c4df
echo "vendor_a_logical_range=11978932224+899739648"
dd if="$super" bs=4096 skip=2924544 count=219663 | sha256sum
'''
try:
    ufs = subprocess.run(base + ["shell", "-T", "sh", "-s"],
                         input=(check + probe).encode(), capture_output=True, timeout=70)
    (aux / "ufs-vendor-live-hash.txt").write_bytes(
        f"boot_id={boot}\nreturn_code={ufs.returncode}\n".encode() + ufs.stdout + ufs.stderr)
except subprocess.TimeoutExpired as exc:
    (aux / "ufs-vendor-live-hash.txt").write_bytes(b"Timed out\n" + (exc.stdout or b"") + (exc.stderr or b""))

p = shell(check)
p.check_returncode()
(aux / "requested-fastboot-at.txt").write_text(datetime.now(timezone.utc).isoformat() + "\n")
subprocess.run(base + ["reboot", "bootloader"], check=True, timeout=12)

