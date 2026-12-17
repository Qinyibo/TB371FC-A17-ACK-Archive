# Test 240. Read timing for a single diagnostic cycle from the ETW-backed run.
import json
import sys
from datetime import datetime
from pathlib import Path

source = Path(sys.argv[1]).resolve()
variant = source.name
events = [json.loads(line) for line in (source / "events.jsonl").read_text(encoding="utf8").splitlines()]
reboot = [row for row in events if row["event"] == "fastboot"
          and len(row["args"]) >= 3 and row["args"][2] == "reboot"]
if len(reboot) != 1:
    raise SystemExit(f"{variant}: expected exactly one reboot request, found {len(reboot)}")
start = reboot[0]["monotonic_s"]
record = [row for row in events if row["event"] == "device-final"]
cdc = [row for row in events if row["event"] == "cdc-open"]
print(f"{variant} reboot_ack={reboot[0]['utc']}")
if cdc:
    print(f"  first CDC read: {cdc[0]['monotonic_s'] - start:.3f} s")
if record:
    row = record[-1]
    print(f"  confirmed Fastboot: {row['monotonic_s'] - start:.3f} s, "
          f"voltage={row['voltage']} mV, retry={row['tries']}")
print(f"  CDC bytes: {(source / 'cdc.bin').stat().st_size}")
