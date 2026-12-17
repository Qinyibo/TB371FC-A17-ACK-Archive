import hashlib
import shutil
from pathlib import Path

target = Path(__file__).resolve().parent
prefix = Path("D:/capture/test-186-ufs-recovery-audit/vendor.img")
original = Path("D:/capture/test-179-ack-ufs-rollback/vendor_a-v192.raw")
backup = target / "vendor-a-before.img"
expected_prefix = "f0aa7f96c915b6d01731d05f4722cba157a06dbbb1970550b9fb24b7b1886c76"
expected_original = "69d0d33d3b2fc9fe95674693f4d5f51140fcb51e0ca4072018d8e7600ad32a65"
expected_current = "b08b1c213f00078be587f28bfeed298f2db80f1e36f463d266d28f38d25cd016"

def digest(path):
    with path.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()

assert prefix.stat().st_size == 541409280 and digest(prefix) == expected_prefix
assert original.stat().st_size == 899739648 and digest(original) == expected_original
with backup.open("xb") as out, prefix.open("rb") as current, original.open("rb") as tail:
    shutil.copyfileobj(current, out, 1 << 22)
    tail.seek(prefix.stat().st_size)
    shutil.copyfileobj(tail, out, 1 << 22)
assert backup.stat().st_size == 899739648
assert digest(backup) == expected_current
print(f"Exact vendor_a rollback matches current on-device SHA-256: {expected_current}")
