import hashlib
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
log_name = "transfer.jsonl"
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
            adb = [str(platform / "adb.exe"), "-s", serial]
            images = {
                "vendor.img": "f0aa7f96c915b6d01731d05f4722cba157a06dbbb1970550b9fb24b7b1886c76",
                "system.img": "688c8152d360d0895142d538e83107a4445abfefacc57ef1df8eff0ecddfa4c9",
            }
            def note(**fields):
                print(json.dumps(dict(utc=datetime.now(timezone.utc).isoformat(),
                                      monotonic=time.monotonic(), **fields)), file=log)
            _, before = call("adb", "shell", "cat /proc/sys/kernel/random/boot_id; cat /proc/uptime")
            base = Path("D:/capture/test-186-ufs-recovery-audit")
            for name, digest in images.items():
                file = base / name
                with file.open("rb") as source:
                    if hashlib.file_digest(source, "sha256").hexdigest() != digest:
                        raise SystemExit(f"Local image verification failed for {name}")
                    source.seek(0)
                    start = time.monotonic()
                    note(event="transfer-start", file=name, bytes=file.stat().st_size)
                    result = subprocess.run(adb + ["shell", "-T", "sha256sum"], stdin=source,
                                            capture_output=True, timeout=180, check=True)
                output = result.stdout.decode("ascii", "replace").strip().split()
                if output != [digest, "-"]:
                    raise SystemExit(f"TWRP digest mismatch for {name}: {output}")
                seconds = time.monotonic() - start
                note(event="transfer-pass", file=name, bytes=file.stat().st_size,
                     seconds=seconds, sha256=digest)
                print(f"TWRP streamed {name} {file.stat().st_size} bytes in {seconds:.2f}s; SHA-256 matched",
                      flush=True)
            _, after = call("adb", "shell", "cat /proc/sys/kernel/random/boot_id; cat /proc/uptime")
            if not before.splitlines() or before.splitlines()[0] != after.splitlines()[0]:
                raise SystemExit("Recovery boot ID changed during the two transfers")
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
