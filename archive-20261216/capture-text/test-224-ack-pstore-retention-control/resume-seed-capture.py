from pathlib import Path
import subprocess
import time
import serial
from serial.tools import list_ports

root = Path("D:/capture/test-224-ack-pstore-retention-control")
deadline = time.monotonic() + 45
ports = [p.device for p in list_ports.comports() if p.vid == 0x1d6b and p.pid == 0x0104 and p.serial_number in (None, "TB371FC-LINUX618-DIAG")]
if len(ports) == 1:
    with serial.Serial(ports[0], 115200, timeout=0.1) as port, (root / "seed" / "cdc.bin").open("ab", buffering=0) as raw:
        while time.monotonic() < deadline:
            try:
                data = port.read(port.in_waiting or 1)
            except (serial.SerialException, OSError):
                break
            if data:
                raw.write(data)
data = (root / "seed" / "cdc.bin").read_bytes()
(root / "seed" / "cdc.log").write_text(data.decode("utf8", "replace"), encoding="utf8")
for line in data.decode("utf8", "replace").splitlines():
    if "TB371FC_PSTORE_" in line or "TB371FC_ANDROID_RETURN" in line:
        print(line)
fb = "D:/TB371FC/platform-tools/fastboot.exe"
while time.monotonic() < deadline:
    result = subprocess.run([fb, "devices"], capture_output=True, timeout=3)
    if result.stdout.split() == [b"TB371FC-UNIT-A", b"fastboot"]:
        print("SEED_RETURNED_FASTBOOT")
        break
    time.sleep(0.7)
else:
    raise SystemExit("Fastboot return unconfirmed")