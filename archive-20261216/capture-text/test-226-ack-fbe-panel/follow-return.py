import json
from pathlib import Path
import subprocess
import time
import serial
from serial.tools import list_ports
root=Path("D:/capture/test-226-ack-fbe-panel")
with (root/"return-followup.log").open("x",encoding="utf-8",buffering=1) as log, (root/"return-followup.bin").open("xb",buffering=0) as raw:
    cutoff=time.monotonic()+45
    port=None
    try:
        while time.monotonic()<cutoff:
            if port is None:
                addresses=[p.device for p in list_ports.comports() if p.vid==0x1d6b and p.pid==0x0104 and p.serial_number in (None,"TB371FC-LINUX618-DIAG")]
                if len(addresses)==1:
                    port=serial.Serial(addresses[0],115200,timeout=.15)
                else:
                    r=subprocess.run(["D:/TB371FC/platform-tools/fastboot.exe","devices"],capture_output=True,timeout=2)
                    if r.stdout.split()==[b"TB371FC-UNIT-A",b"fastboot"]:
                        log.write("SAME_DEVICE_FASTBOOT\n")
                        print("SAME_DEVICE_FASTBOOT")
                        break
                    time.sleep(.7)
                    continue
            try:
                data=port.read(port.in_waiting or 1)
            except (OSError,serial.SerialException):
                port.close()
                port=None
                continue
            if data:
                raw.write(data)
                log.write(data.decode("utf-8","replace"))
        else:
            print("No Fastboot re-enumeration in the follow-up window")
    finally:
        if port is not None:
            port.close()