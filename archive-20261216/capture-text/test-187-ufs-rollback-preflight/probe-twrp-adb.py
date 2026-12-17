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
log_name = "twrp-adb-readonly-followup.jsonl" if resume else "twrp-adb-readonly.jsonl"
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
                 "command -v dmctl; command -v lpdump; command -v sha256sum; "
                 "ls -l /dev/block/by-name/super /dev/block/by-name/recovery_a; cat /proc/mounts",
                 timeout=6)
            call("adb", "shell", "sha256sum /dev/block/by-name/recovery_a", timeout=14)
            call("adb", "shell", "dd if=/dev/block/by-name/super bs=4096 count=512 2>/dev/null | sha256sum",
                 timeout=8)
            for _ in range(4):
                call("adb", "shell", "cat /proc/sys/kernel/random/boot_id; cat /proc/uptime", timeout=2)
                time.sleep(.7)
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
