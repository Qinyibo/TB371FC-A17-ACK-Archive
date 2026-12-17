import base64
import hashlib
import re
from pathlib import Path
import sys

capture = Path(sys.argv[1])
data = capture.read_bytes()
record = re.findall(
    rb"(?m)^([0-9a-f]{64})[ \t]+/sys/kernel/debug/tb371fc_xbl_uefi_log\r?\n"
    rb"TB371FC_XBL_BASE64_BEGIN\r?\n([A-Za-z0-9+/=\r\n]+)"
    rb"^TB371FC_XBL_BASE64_END\r?$", data
)
if len(record) != 1:
    raise SystemExit(f"Expected one complete snapshot with digest, found {len(record)}")
expected, encoded = record[0]
raw = base64.b64decode(b"".join(encoded.splitlines()), validate=True)
digest = hashlib.sha256(raw).hexdigest()
if len(raw) != 0x14000 or digest.encode("ascii") != expected:
    raise SystemExit(f"Snapshot integrity check failed: {len(raw)} bytes, sha256={digest}")
with (capture.parent / "xbl-uefi.bin").open("xb") as output:
    output.write(raw)
nonzero = sum(byte != 0 for byte in raw)
print(f"bytes={len(raw)}, sha256={digest}, nonzero={nonzero}")
print("known signatures:")
for label in (b"QC_IMAGE_VERSION_STRING", b"BOOT.MXF", b"UEFI", b"XBL", b"ABL",
              b"LinuxLoader", b"ExitBootServices", b"Kernel", b"recovery_a", b"boot_a"):
    offsets = [f"0x{match.start():x}" for match in re.finditer(re.escape(label), raw, re.IGNORECASE)]
    if offsets:
        print(f"{label.decode('ascii')}: {len(offsets)} matches, first {offsets[0]}")
