from hashlib import sha256
import json
from pathlib import Path
import subprocess

out = Path(__file__).resolve().parent
adb = "E:/android-sdk/platform-tools/adb.exe"
route = None
for port in (5037, 5038, 5039):
    cmd = [adb, "-P", str(port), "-s", "TB371FC-UNIT-A"]
    r = subprocess.run([*cmd, "get-state"], capture_output=True, text=True, timeout=4)
    if r.returncode == 0 and r.stdout.strip() == "recovery":
        route = cmd
        break
if route is None:
    raise SystemExit("No verified recovery connection")

info = subprocess.check_output([*route, "shell", "set -e; id -u; getprop ro.twrp.version; "
    "getprop ro.boot.serialno; getprop ro.boot.slot_suffix; cat /proc/sys/kernel/random/boot_id; "
    "cat /sys/class/power_supply/battery/voltage_now; blockdev --getsize64 /dev/block/by-name/dtbo_a; "
    "sha256sum /dev/block/by-name/dtbo_a /dev/block/by-name/recovery_a"],
    text=True, timeout=10).splitlines()
assert info[:4] == ["0", "3.7.1_12-0", "TB371FC-UNIT-A", "_a"] and info[6] == "25165824"
assert info[8].split()[0] == "2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7"
board_digest = info[7].split()[0]
raw = subprocess.check_output([*route, "exec-out",
    "dd if=/dev/block/by-name/dtbo_a bs=4096 count=6144 status=none 2>/dev/null"], timeout=12)
assert len(raw) == 25165824 and sha256(raw).hexdigest() == board_digest
with (out / "dtbo-a-original.img").open("xb") as target:
    target.write(raw)
(out / "dtbo-a-original.json").write_text(json.dumps(dict(
    serial=info[2], slot="a", partition="dtbo_a", bytes=len(raw), sha256=board_digest,
    port=route[2], boot_id=info[4]), indent=2) + "\n")
extra = subprocess.check_output([*route, "shell",
    "cat /proc/cmdline; getprop ro.boot.bootreason; getprop ro.boot.verifiedbootstate; "
    "cat /proc/mounts | grep -i pstore; ls /sys/fs/pstore; ls -l /proc/last_kmsg || true"],
    text=True, timeout=8, stderr=subprocess.STDOUT)
(out / "recovery-and-dtbo.txt").write_text("\n".join(info) + "\n" + extra)
print("\n".join(info), extra, sep="\n")