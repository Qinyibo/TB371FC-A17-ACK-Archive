import importlib.util
import json
from pathlib import Path
import time
from types import SimpleNamespace

base = Path(__file__).parent
repo = Path("<HOST-HOME>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification")
spec = importlib.util.spec_from_file_location("rescue", repo / "scripts/run-tb371fc-unattended.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
args = SimpleNamespace(adb="D:/TB371FC/platform-tools/adb.exe",
                       fastboot="D:/TB371FC/platform-tools/fastboot.exe", serial="TB371FC-UNIT-A",
                       out=base, backup_digest=module.BACKUP_SHA,
                       android_build="OPD2413_16.0.0.210(CN01)")
if module.require(module.run(args.adb, args.serial, "get-state"), "ADB state").strip() != "recovery":
    raise SystemExit("Expected TWRP recovery")
slot = module.require(module.run(args.adb, args.serial, "shell", "getprop","ro.boot.slot_suffix"), "Slot")
if slot.strip() != "_a":
    raise SystemExit(f"Unexpected slot {slot!r}")
module.verify_restored_recovery(args)
print("Original recovery_a readback verified", flush=True)
module.require(module.run(args.adb,args.serial,"reboot"), "Boot from original TWRP")
deadline = time.monotonic() + 100
while time.monotonic() < deadline:
    if module.android_ready(args):
        (base/"coloros-boot.json").write_text(json.dumps(dict(serial=args.serial, slot="a",
            build=args.android_build, boot_completed=True), indent=2) + "\n")
        print("ColorOS exact expected build reached boot completion", flush=True)
        break
    code, state = module.run(args.adb,args.serial,"get-state")
    if code == 0 and state.strip() == "device":
        _, details = module.run(args.adb,args.serial,"shell",
                                "getprop ro.build.display.id; getprop ro.boot.slot_suffix; getprop sys.boot_completed")
        if details.splitlines()[-1:] == ["1"]:
            (base/"coloros-observed.txt").write_text(details+"\n",encoding="utf8")
            print("Android completed boot; observed build and slot: " + repr(details), flush=True)
            break
    time.sleep(2)
else:
    raise SystemExit("ColorOS boot completion was not observable")
