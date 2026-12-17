import hashlib
import json
from pathlib import Path
import re
import subprocess
import time
from datetime import datetime, timezone

folder = Path(__file__).resolve().parent
backup = Path("D:/TB371FC-release/.patch_cache_v142/boot_a-kb53-ksu33055.img")
serial = "TB371FC-UNIT-A"
flags = (5037, 5038, 5039)
adb = "E:/android-sdk/platform-tools/adb.exe"
fb = ["D:/TB371FC/platform-tools/fastboot.exe", "-s", serial]

with (folder / "boot-a-original-rehearsal.jsonl").open("x", encoding="utf-8", buffering=1) as log:
    def run(command, *args, timeout=5):
        try:
            result = subprocess.run([*command, *args], capture_output=True, text=True,
                                    errors="replace", timeout=timeout)
            code, text = result.returncode, (result.stdout + result.stderr).strip()
        except subprocess.TimeoutExpired:
            code, text = 124, ""
        stamp = datetime.now(timezone.utc).isoformat()
        log.write(json.dumps(dict(utc=stamp, monotonic=time.monotonic(), command=command,
                                  args=args, code=code, output=text)) + "\n")
        return code, text

    def checked(command, *args, timeout=5):
        code, text = run(command, *args, timeout=timeout)
        if code:
            raise RuntimeError(f"{args}: {text}")
        return text

    def getvar(key):
        text = checked(fb, "getvar", key)
        values = re.findall(rf"(?m)^{re.escape(key)}:\s*(\S+)", text)
        if len(values) != 1:
            raise RuntimeError(f"No verified {key}: {text}")
        return values[0]

    def recovery(timeout=55):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            for port in flags:
                command = [adb, "-P", str(port), "-s", serial]
                if run(command, "get-state", timeout=2) == (0, "recovery"):
                    result = checked(command, "shell", "getprop ro.twrp.version; getprop ro.boot.serialno; "
                                     "getprop ro.boot.slot_suffix; id -u; cat /proc/sys/kernel/random/boot_id")
                    lines = result.splitlines()
                    if len(lines) == 5 and lines[:4] == ["3.7.1_12-0", serial, "_a", "0"]:
                        return command, lines[-1]
                    raise RuntimeError(f"Unexpected recovery {result}")
            time.sleep(.65)
        raise RuntimeError("None of the active ADB servers regained the verified tablet")

    digest = "6f77311bff0f41c2e07e0d377c55c9601f8f3c805813dc2f755a1f2a106d089e"
    with backup.open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == digest
    assert backup.stat().st_size == 100663296

    twrp, old_id = recovery(4)
    assert old_id == "33984f74-06f8-4566-9296-c6dccea0c3e3"
    device_digest = checked(twrp, "shell", "sha256sum /dev/block/by-name/boot_a")
    assert device_digest.split() == [digest, "/dev/block/by-name/boot_a"]

    checked(twrp, "reboot", "bootloader")
    deadline = time.monotonic() + 25
    while time.monotonic() < deadline:
        if run(fb, "getvar", "is-userspace", timeout=2)[0] == 0:
            break
        time.sleep(.4)
    else:
        raise RuntimeError("Bootloader did not return")

    expected = {"is-userspace": "no", "product": "spinel", "serialno": serial,
                "unlocked": "yes", "current-slot": "a", "battery-soc-ok": "yes",
                "snapshot-update-status": "none", "slot-unbootable:a": "no"}
    for key, value in expected.items():
        assert getvar(key) == value, key
    assert int(getvar("partition-size:boot_a"), 0) == backup.stat().st_size
    assert int(getvar("battery-voltage")) >= 3700
    assert int(getvar("slot-retry-count:a")) >= 2
    result = checked(fb, "flash", "boot_a", str(backup), timeout=65)
    assert re.search(r"Writing 'boot_a'.*OKAY", result)
    print("Wrote identical original boot_a, bootloader confirmed", flush=True)
    checked(fb, "reboot", "recovery")
    twrp, new_id = recovery()
    assert new_id != old_id
    checks = checked(twrp, "shell", "set -eu; set -o pipefail; "
                     "sha256sum /dev/block/by-name/boot_a /dev/block/by-name/recovery_a; "
                     "dd if=/dev/block/mapper/system_a bs=4096 count=423717 status=none | sha256sum; "
                     "dd if=/dev/block/by-name/super bs=4096 skip=2924544 count=219663 status=none | sha256sum",
                     timeout=35)
    want = [digest, "2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7",
            "a1175c0bf04914e47a8d5e447777d1248b0e7bf390b8a81d86343bf9705c72c2",
            "69d0d33d3b2fc9fe95674693f4d5f51140fcb51e0ca4072018d8e7600ad32a65"]
    assert [line.split()[0] for line in checks.splitlines()] == want
    print(checks, flush=True)
    print(f"Original boot_a, recovery_a, system_a prefix and vendor_a UFS extent passed on fresh TWRP boot {new_id} ({twrp[2]})", flush=True)