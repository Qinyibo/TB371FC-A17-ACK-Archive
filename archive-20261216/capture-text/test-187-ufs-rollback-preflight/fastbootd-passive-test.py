import json
from pathlib import Path
import subprocess
import time
from datetime import datetime, timezone

directory = Path(__file__).parent
fastboot = ["D:/TB371FC/platform-tools/fastboot.exe", "-s", "TB371FC-UNIT-A"]
proc = None
test_start = time.monotonic()

with (directory / "fastbootd-passive-test.jsonl").open("x", encoding="utf8", buffering=1) as log:
    def query(*args, timeout=2):
        started = time.monotonic()
        try:
            result = subprocess.run(fastboot + list(args), capture_output=True, timeout=timeout)
            code, output = result.returncode, result.stdout + result.stderr
        except subprocess.TimeoutExpired as exc:
            code, output = 124, (exc.stdout or b"") + (exc.stderr or b"")
        item = dict(utc=datetime.now(timezone.utc).isoformat(), mono_ms=int((started-test_start)*1000),
                    elapsed_ms=int((time.monotonic()-started)*1000), args=args, code=code,
                    output=output.decode("utf8", "replace").strip())
        log.write(json.dumps(item, ensure_ascii=False) + "\n")
        return code, item["output"]

    for variable, expected in (
        ("product", "spinel"), ("serialno", "TB371FC-UNIT-A"), ("current-slot", "a"),
        ("is-userspace", "no"), ("unlocked", "yes"), ("battery-soc-ok", "yes"),
        ("snapshot-update-status", "none"),
    ):
        code, output = query("getvar", variable)
        if code or f"{variable}: {expected}" not in output:
            raise SystemExit(f"Unexpected {variable}: {output}")
    try:
        proc = subprocess.Popen(
            ["pwsh.exe", "-NoLogo", "-NoProfile", "-File",
             "D:/capture/test-186-ufs-recovery-audit/watch-fastboot-pnp.ps1",
             "-Path", str(directory / "fastbootd-passive-pnp.jsonl"), "-Seconds", "79"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        time.sleep(2)
        if proc.poll() is not None:
            raise SystemExit("PnP collector did not start")
        code, output = query("reboot", "fastboot")
        if code:
            raise SystemExit(output)
        time.sleep(31)
        seen = False
        for _ in range(4):
            code, output = query("getvar", "is-userspace", timeout=1.5)
            if code == 0 and "is-userspace: yes" in output:
                seen = True
                break
        if seen:
            for variable in ("serialno", "product", "current-slot", "is-logical:system_a",
                             "partition-size:system_a", "is-logical:vendor_a", "partition-size:vendor_a"):
                query("getvar", variable, timeout=1.5)
        for _ in range(18):
            code, output = query("reboot", "bootloader", timeout=1.2)
            if code == 0:
                break
            time.sleep(.17)
        for _ in range(10):
            code, output = query("getvar", "is-userspace", timeout=1.5)
            if code == 0 and "is-userspace: no" in output:
                for variable in ("product", "serialno", "current-slot", "battery-voltage"):
                    query("getvar", variable)
                print("Confirmed return to bootloader Fastboot", flush=True)
                break
        else:
            raise SystemExit("Unable to confirm return to bootloader")
    finally:
        if proc is not None and proc.poll() is None:
            try:
                proc.wait(timeout=30)
            except subprocess.TimeoutExpired:
                proc.terminate()
