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
deadline = time.monotonic() + 40
while time.monotonic() < deadline:
    if tool.run(args.adb, args.serial, "get-state")[1].strip() == "recovery":
        info = tool.require(tool.run(args.adb, args.serial, "shell",
            "getprop ro.twrp.version; getprop ro.boot.slot_suffix; id -u; cat /proc/sys/kernel/random/boot_id"),
            "Identify TWRP")
        lines = info.splitlines()
        if len(lines) != 4 or lines[:3] != ["3.7.1_12-0", "_a", "0"]:
            raise SystemExit(f"Unexpected independent recovery: {info!r}")
        (out / "twrp-identity.txt").write_text(info)
        tool.verify_restored_recovery(args)
        print("A-slot original TWRP recovery_a full readback verified", flush=True)
        exit()
    time.sleep(0.6)
raise SystemExit("Original TWRP ADB unavailable")