import hashlib
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parent
adb = ["D:/TB371FC/platform-tools/adb.exe", "-P", "5037", "-s", "TB371FC-UNIT-A"]
node = "/dev/block/bootdevice/by-name/metadata"
assert subprocess.check_output(adb + ["get-state"], timeout=6, text=True).strip() == "recovery"
state = subprocess.check_output(
    adb + ["shell", "getprop ro.boot.slot_suffix; "
           "blockdev --getsize64 /dev/block/bootdevice/by-name/metadata; "
           "blockdev --getsize64 /dev/block/bootdevice/by-name/userdata; "
           "grep -E ' /metadata | /data ' /proc/mounts || true"],
    timeout=15, text=True,
)
assert state.splitlines()[0:2] == ["_a", "16777216"]
assert " /metadata " not in state
cmd = adb + ["shell", f"sha256sum {node}"]
before = subprocess.check_output(cmd, text=True, timeout=30).split()[0]
destination = root / "metadata-local-rollback.img"
with destination.open("xb") as file:
    subprocess.run(adb + ["exec-out", "cat", node], stdout=file, check=True, timeout=40)
assert destination.stat().st_size == 16777216
with destination.open("rb") as file:
    assert hashlib.file_digest(file, "sha256").hexdigest() == before
assert subprocess.check_output(cmd, text=True, timeout=30).split()[0] == before
with (root / "storage-layout.txt").open("x", encoding="ascii") as f:
    f.write(state)
    f.write(f"{before}  {destination.name}\n")
print(state)
print(f"Exact 16 MiB metadata backup verified twice: {before}")
