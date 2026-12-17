import json
from pathlib import Path
import subprocess
import time
from datetime import datetime, timezone

root = Path(__file__).parent
args = ["D:/TB371FC/platform-tools/fastboot.exe", "-s", "TB371FC-UNIT-A"]
with (root / "fastbootd-passive-followup.jsonl").open("x", encoding="utf-8", buffering=1) as output:
    def run(*command, timeout=1.4):
        begin = time.monotonic()
        try:
            r = subprocess.run(args + list(command), capture_output=True, timeout=timeout)
            code, data = r.returncode, r.stdout + r.stderr
        except subprocess.TimeoutExpired as exc:
            code, data = 124, (exc.stdout or b"") + (exc.stderr or b"")
        record = dict(utc=datetime.now(timezone.utc).isoformat(), monotonic=begin, args=command,
                      elapsed_ms=round((time.monotonic()-begin)*1000), code=code,
                      output=data.decode("utf8","replace").strip())
        print(json.dumps(record,ensure_ascii=False), file=output)
        return record["output"]

    confirmations = []
    for name in ["is-userspace", "serialno", "product", "current-slot", "is-logical:system_a",
                 "partition-size:system_a", "is-logical:vendor_a", "partition-size:vendor_a"]:
        confirmations.append(run("getvar", name))
        time.sleep(.1)
    if not any("is-userspace: no" in text for text in confirmations[:1]):
        for _ in range(25):
            status=run("reboot", "bootloader")
            if "OKAY" in status:
                break
            time.sleep(.2)
    deadline = time.monotonic() + 18
    while time.monotonic() < deadline:
        status=run("getvar", "is-userspace")
        if "is-userspace: no" in status:
            for name in ("product","serialno","current-slot","battery-voltage"):
                run("getvar",name)
            print("Returned to same-device bootloader", flush=True)
            break
        time.sleep(.3)
    else:
        raise SystemExit("Bootloader return could not be confirmed")
