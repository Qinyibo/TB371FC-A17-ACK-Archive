import json
from pathlib import Path
import subprocess
import sys
import time
from datetime import datetime, timezone

root = Path(__file__).parent
serial = "TB371FC-UNIT-A"
platform = Path("D:/TB371FC/platform-tools")
resume = len(sys.argv) == 2 and sys.argv[1] == "--already-in-recovery"
log_name = "twrp-adb-logical-support.jsonl"
with (root / log_name).open("x", encoding="utf-8", buffering=1) as log:
    def call(tool, *args, timeout=3):
        begin = time.monotonic()
        try:
            r = subprocess.run([str(platform / (tool + ".exe")), "-s", serial, *args],
                               capture_output=True, timeout=timeout)
            code, data = r.returncode, r.stdout + r.stderr
        except subprocess.TimeoutExpired as exc:
            code, data = 124, (exc.stdout or b"") + (exc.stderr or b"")
        output = data.decode("utf8", "replace").strip()
        print(json.dumps(dict(utc=datetime.now(timezone.utc).isoformat(), monotonic=begin,
                              tool=tool, args=args, code=code, output=output),
                         ensure_ascii=False), file=log)
        return code, output

    if not resume:
        for name, value in (("product","spinel"),("serialno",serial),("current-slot","a"),("is-userspace","no")):
            code, output = call("fastboot", "getvar", name)
            if code or f"{name}: {value}" not in output:
                raise SystemExit(f"Unexpected {name}: {output}")
        code, output = call("fastboot", "reboot", "recovery")
        if code and "OKAY" not in output:
            raise SystemExit(output)
    ready = False
    deadline = time.monotonic() + 47
    while time.monotonic() < deadline:
        code, output = call("adb", "get-state", timeout=2)
        if code == 0 and output in ("recovery", "device"):
            _, proof = call("adb", "shell", "getprop ro.twrp.version; getprop ro.boot.slot_suffix; id -u")
            if any(line == "3.7.1" or line.startswith("3.7.1_") for line in proof.splitlines()) and "_a" in proof.splitlines() and "0" in proof.splitlines():
                ready = True
                break
        time.sleep(.7)
    if ready:
        try:
            call("adb", "shell",
                 "cat /proc/sys/kernel/random/boot_id; cat /proc/uptime; "
                 "ls -l /dev/block/mapper /dev/block/mapper/system_a /dev/block/mapper/vendor_a; "
                 "command -v dmsetup; command -v dmctl; command -v lpdump; command -v blockdev; "
                 "ls -l /dev/device-mapper /dev/mapper/control; "
                 "cat /sys/class/block/sda6/size; cat /proc/mounts",
                 timeout=5)
            code, digest = call(
                "adb", "shell",
                "set -e; set -o pipefail; super=/dev/block/by-name/super; "
                "test \"$(blockdev --getsize64 \"$super\")\" = 12884901888; "
                "prefix=$(dd if=\"$super\" bs=4096 count=512 2>/dev/null | sha256sum); "
                "set -- $prefix; test \"$1\" = e997550814fc5ecca347a97930d953152a8fa97d8b050411166044008c66c4df; "
                "dd if=\"$super\" bs=1048576 skip=32 count=9472 2>/dev/null | sha256sum",
                timeout=75)
            if code != 0 or not digest.startswith("257a138b48afb87e3cd46c19052d3e74901c85de0a1b086655d02ad86af522e7 "):
                print("TWRP system_a full hash is unverified", flush=True)
            else:
                print("TWRP system_a full hash matched", flush=True)
            call("adb", "shell", "cat /proc/sys/kernel/random/boot_id; cat /proc/uptime")
        finally:
            call("adb", "reboot", "bootloader")
    until=time.monotonic()+16
    while time.monotonic() < until:
        code, output = call("fastboot","getvar","is-userspace",timeout=2)
        if code == 0 and "is-userspace: no" in output:
            call("fastboot","getvar","product")
            call("fastboot","getvar","battery-voltage")
            print(f"TWRP root ADB={ready}; returned to bootloader", flush=True)
            break
        time.sleep(.3)
    else:
        raise SystemExit("No automatic return to bootloader")
