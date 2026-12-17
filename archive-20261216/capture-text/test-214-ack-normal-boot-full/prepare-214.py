import hashlib
from pathlib import Path
import shutil
import subprocess

root = Path(__file__).resolve().parent
expected_boot = "123f86d1650656ad2581687d59d5bc587b3948d6852ed8e667415dc501833626"
expected_image = "5ca16497e530dc8a350b166a1464e0fecb5888b88947d8f06da1313a67d40171"
expected_recovery = "2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7"
length = 100663296
image = Path("D:/capture/test-213-ack-f2fs-ro/test-213.img")
restore = root / "boot-a-before.img"
candidate = root / "test-214-full.img"
adb = ["D:/TB371FC/platform-tools/adb.exe", "-P", "5037", "-s", "TB371FC-UNIT-A"]
boot_node = "/dev/block/bootdevice/by-name/boot_a"
recovery_node = "/dev/block/bootdevice/by-name/recovery_a"

def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()

def device_state():
    return subprocess.check_output(
        adb + ["shell", f"getprop ro.boot.slot_suffix; blockdev --getsize64 {boot_node}; "
               f"sha256sum {boot_node} {recovery_node}"],
        timeout=30, text=True,
    ).splitlines()

assert subprocess.check_output(adb + ["get-state"], text=True, timeout=5).strip() == "recovery"
assert digest(image) == expected_image
assert image.stat().st_size == 57110528
before = device_state()
assert [line.split()[0] for line in before] == ["_a", str(length), expected_boot, expected_recovery]
with restore.open("xb") as file:
    subprocess.run(adb + ["exec-out", "cat", boot_node], stdout=file, check=True, timeout=90)
assert restore.stat().st_size == length
assert digest(restore) == expected_boot
assert device_state() == before
with candidate.open("xb") as copy, image.open("rb") as source:
    shutil.copyfileobj(source, copy, 1 << 20)
    copy.truncate(length)
with candidate.open("rb") as copy:
    assert hashlib.sha256(copy.read(image.stat().st_size)).hexdigest() == expected_image
    assert not any(copy.read())
assert candidate.stat().st_size == length
with (root / "SHA256SUMS").open("x", encoding="ascii") as sums:
    for path in (restore, candidate):
        line = f"{digest(path)}  {path.name}"
        print(line)
        print(line, file=sums)
