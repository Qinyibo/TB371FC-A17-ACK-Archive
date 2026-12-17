import time
from pathlib import Path
from serial import Serial
from serial.tools.list_ports import comports

root=Path(r"D:/capture/test-243-fbe-live-qualification")
ports=[p.device for p in comports() if (p.vid,p.pid,p.serial_number)==(0x1d6b,0x0104,"TB371FC-LINUX618-DIAG")]
if len(ports)!=1:
    raise SystemExit(f"Expected one diagnostic port, got {ports}")
until=time.monotonic()+100
with root.joinpath("resumed-cdc.bin").open("xb", buffering=0) as dst, Serial(ports[0],115200,timeout=.25) as port:
    while time.monotonic()<until:
        try:
            dst.write(port.read(port.in_waiting or 1))
        except (OSError, ValueError) as e:
            print(f"CDC ended: {e}")
            break
