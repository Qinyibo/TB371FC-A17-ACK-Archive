import datetime
import json
import os
from pathlib import Path
import subprocess
import time

output = Path(__file__).resolve().with_name("adb-observation.jsonl")
adb = ["D:/TB371FC/platform-tools/adb.exe", "-P", "5038"]
environment = os.environ | {"ADB_LIBUSB": "1"}
serials = {"TB371FC-LINUX618-DIAG", "TB371FC-UNIT-A"}
selectors = (
    "uname -r; cat /proc/sys/kernel/random/boot_id; getprop ro.build.version.sdk; "
    "getprop ro.adb.secure; getprop sys.boot_completed; getprop init.svc.zygote; "
    "pidof system_server surfaceflinger; getprop sys.usb.ffs.ready"
)
last_transport = None
last_sample = 0
deadline = time.monotonic() + 115

def invoke(args, timeout):
    try:
        result = subprocess.run(adb + args, env=environment, capture_output=True,
                                timeout=timeout, text=True, encoding="utf-8", errors="replace")
        return {"code": result.returncode, "stdout": result.stdout, "stderr": result.stderr}
    except subprocess.TimeoutExpired:
        return {"code": 124, "stdout": "", "stderr": "timeout"}

with output.open("x", encoding="utf-8", buffering=1) as stream:
    def note(event, result):
        stream.write(json.dumps({"utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                                 "monotonic_s": time.monotonic(), "event": event, **result}) + "\n")

    while time.monotonic() < deadline:
        result = invoke(["devices", "-l"], 2)
        if result != last_transport:
            note("adb-devices", result)
            last_transport = result
        rows = [line.split() for line in result["stdout"].splitlines()]
        for row in rows:
            if len(row) > 1 and row[0] in serials and row[1] == "device" and time.monotonic() >= last_sample:
                last_sample = time.monotonic() + 5
                note("authenticated-adb-sample", invoke(["-s", row[0], "shell", selectors], 3))
                note("android-crash-log",
                     invoke(["-s", row[0], "logcat", "-b", "crash", "-d", "-t", "100"], 3))
        time.sleep(0.85)