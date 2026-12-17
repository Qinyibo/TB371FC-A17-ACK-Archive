import hashlib
from pathlib import Path
import subprocess
out = Path(__file__).resolve().parent
process = subprocess.run(
    ["E:/android-sdk/platform-tools/adb.exe", "-P", "5037", "-s", "TB371FC-UNIT-A", "exec-out",
     "dd if=/dev/block/by-name/super bs=4096 count=512 status=none 2>/dev/null"],
    check=True, capture_output=True, timeout=10,
)
data = process.stdout
digest = hashlib.sha256(data).hexdigest()
if len(data) != 2097152 or digest != "e997550814fc5ecca347a97930d953152a8fa97d8b050411166044008c66c4df":
    raise SystemExit(f"Wrong live prefix {len(data)} {digest}")
with (out / "super-original-prefix.bin").open("xb") as target:
    target.write(data)
print("Verified live super metadata prefix", digest)