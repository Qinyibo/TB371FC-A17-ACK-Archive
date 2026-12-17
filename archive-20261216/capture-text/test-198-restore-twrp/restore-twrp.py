import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import time

out = Path(__file__).resolve().parent
path = Path("<HOST-HOME>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification/scripts/run-tb371fc-unattended.py")
spec = importlib.util.spec_from_file_location("unattended", path)
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)
backup = Path("<HOST-HOME>/Documents/Codex/2026-11-20/new-chat-6/outputs/tb371fc-overnight-20261128/run-a-001/recovery-original.img")
args = SimpleNamespace(serial="TB371FC-UNIT-A", out=out,
                       fastboot="D:/TB371FC/platform-tools/fastboot.exe",
                       adb="D:/TB371FC/platform-tools/adb.exe",
                       backup=backup, backup_evidence=backup.with_suffix(".json"),
                       android_build="OPD2413_16.0.0.210(CN01)")
tool.select_rollback(args)
preflight = tool.verify_fastboot(args)
for key in ("battery-voltage", "battery-soc-ok", "snapshot-update-status",
            "slot-retry-count:a", "slot-unbootable:a"):
    preflight[key] = tool.fastboot_variable(args, key)
(out / "recovery-preflight.json").write_text(json.dumps(preflight, indent=2) + "\n")
if (int(preflight["battery-voltage"]) < 3700 or preflight["battery-soc-ok"] != "yes"
    or preflight["snapshot-update-status"] != "none" or
    preflight["slot-unbootable:a"] != "no" or int(preflight["slot-retry-count:a"]) < 2):
    raise SystemExit(f"TWRP preflight rejected: {preflight}")
result = tool.write_recovery(args, args.backup, args.backup_digest)
(out / "recovery-flash.txt").write_text(result)
if "Writing 'recovery_a'" not in result or "OKAY" not in result:
    raise SystemExit("Recovery write unconfirmed")
print("Original TWRP written to recovery_a", flush=True)
tool.require(tool.run(args.fastboot, args.serial, "reboot", "recovery"),
             "Reboot to independent TWRP")

deadline = time.monotonic() + 55
adb = "E:/android-sdk/platform-tools/adb.exe"
def command(port, *cmd, timeout=4):
    import subprocess
    try:
        r = subprocess.run([adb, "-P", str(port), "-s", args.serial, *cmd],
                           text=True, capture_output=True, timeout=timeout)
        return r.returncode, r.stdout.strip()
    except subprocess.TimeoutExpired:
        return 124, ""

while time.monotonic() < deadline:
    for port in (5037, 5038, 5039):
        if command(port, "get-state") != (0, "recovery"):
            continue
        rc, report = command(port, "shell",
          "set -e; getprop ro.twrp.version; getprop ro.boot.serialno; "
          "getprop ro.boot.slot_suffix; id -u; cat /proc/sys/kernel/random/boot_id; "
          "blockdev --getsize64 /dev/block/by-name/recovery_a; "
          "sha256sum /dev/block/by-name/recovery_a /dev/block/by-name/dtbo_a",
          timeout=20)
        lines = report.splitlines()
        if (rc or len(lines) != 8 or lines[:4] != ["3.7.1_12-0", args.serial, "_a", "0"]
            or int(lines[5]) != 104857600 or lines[6].split()[0] != args.backup_digest
            or lines[7].split()[0] != "d82c51b5b85c8a9c7d8a163d4fc24e61f7abbd93f5728a7235dcfb809e3b8b17"):
            raise SystemExit(f"TWRP readback guard failed port {port}: {report}")
        (out / "twrp-identity-readback.txt").write_text(f"adb_port={port}\n{report}\n")
        print(f"Verified original TWRP on A: {report}", flush=True)
        raise SystemExit(0)
    time.sleep(0.7)
raise SystemExit("Original TWRP ADB unavailable")