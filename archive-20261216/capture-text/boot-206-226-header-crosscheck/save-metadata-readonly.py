import hashlib
from pathlib import Path
import subprocess

adb = ["D:/TB371FC/platform-tools/adb.exe", "-s", "TB371FC-UNIT-A"]
device_path = "/dev/block/bootdevice/by-name/metadata"
block = "/dev/block/sda11"
output = Path(__file__).resolve().with_name("metadata-original.raw")
pending = output.with_suffix(".raw.pending")

def query(*args):
    return subprocess.run(adb + list(args), timeout=30, check=True,
                          capture_output=True, text=True).stdout.strip()

def fingerprint():
    return query("shell", "sha256sum", device_path).split()[0]

def boot_id():
    return query("shell", "cat", "/proc/sys/kernel/random/boot_id")

assert not output.exists() and not pending.exists()
assert query("get-state") == "recovery"
assert query("shell", "id", "-u") == "0"
assert query("shell", "getprop", "ro.boot.slot_suffix") == "_a"
assert query("shell", "readlink", "-f", device_path) == block
assert query("shell", "blockdev", "--getsize64", device_path) == "16777216"
before = fingerprint()
original_boot = boot_id()
with pending.open("xb") as payload:
    subprocess.run(adb + ["exec-out", "dd", "if=" + device_path, "bs=1048576", "count=16", "status=none"],
                   stdout=payload, timeout=40, check=True)
with pending.open("rb") as payload:
    local = hashlib.file_digest(payload, "sha256").hexdigest()
assert pending.stat().st_size == 16777216 and local == before == fingerprint()
assert original_boot == boot_id()
pending.rename(output)
print(f"Recovery read-only backup verified: 16777216 bytes, {local}")