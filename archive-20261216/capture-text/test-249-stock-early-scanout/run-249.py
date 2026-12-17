from hashlib import file_digest
import json
from pathlib import Path
import re
import subprocess
import time
from datetime import datetime, timezone

out = Path(__file__).resolve().parent
serial = "TB371FC-UNIT-A"
adb = "D:/TB371FC/platform-tools/adb.exe"
fastboot = "D:/TB371FC/platform-tools/fastboot.exe"
fb = [fastboot, "-s", serial]
routes = [[adb, "-P", str(port), "-s", serial] for port in (5037,)]
original_recovery = "2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7"
original_dtbo = "d82c51b5b85c8a9c7d8a163d4fc24e61f7abbd93f5728a7235dcfb809e3b8b17"
probe = "androidboot.tb371fc_boot_probe=199"

with (out / "events.jsonl").open("x", encoding="utf8", buffering=1) as events:
    def run(command, *args, timeout=4):
        try:
            p = subprocess.run([*command, *args], text=True, errors="replace",
                               capture_output=True, timeout=timeout)
            result = p.returncode, (p.stdout + p.stderr).strip()
        except subprocess.TimeoutExpired:
            result = 124, ""
        events.write(json.dumps(dict(utc=datetime.now(timezone.utc).isoformat(),
                                     monotonic=time.monotonic(), command=command,
                                     args=args, rc=result[0], log=result[1])) + "\n")
        return result

    def checked(command, *args, timeout=4):
        status, detail = run(command, *args, timeout=timeout)
        if status:
            raise RuntimeError(f"{args}: {detail}")
        return detail

    def getvar(key):
        r = checked(fb, "getvar", key)
        found = re.findall(rf"(?m)^{re.escape(key)}:\s*(\S+)", r)
        if len(found) != 1:
            raise RuntimeError(f"{key}: {r}")
        return found[0]

    def fastboot_ready(timeout=25):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            code, detail = run([fastboot], "devices")
            if code == 0 and detail.split() == [serial, "fastboot"]:
                return True
            time.sleep(.5)
        return False

    def sha(path):
        with path.open("rb") as stream:
            return file_digest(stream, "sha256").hexdigest()

    o = Path("D:/TB371FC-release/.patch_cache_v142/boot_a-kb53-ksu33055.img")
    assert o.stat().st_size == 100663296
    assert sha(o) == "6f77311bff0f41c2e07e0d377c55c9601f8f3c805813dc2f755a1f2a106d089e"
    candidate = Path("D:/capture/test-249-stock-early-scanout/test-249.img")
    recorded = (candidate.parent / "boot.sha256").read_text().split()
    assert len(recorded) == 2 and recorded[1] == "test-249.img" and sha(candidate) == recorded[0]
    assert candidate.stat().st_size == 100663296
    assert sha(candidate) == "ac48df9b9051c370e14d1e4aa129f7345d30c13739d8b953e0146610ed25fa34"
    assert sha(Path("D:/capture/test-214-ack-normal-boot-full/boot-a-before.img")) == "123f86d1650656ad2581687d59d5bc587b3948d6852ed8e667415dc501833626"
    initial = [r for r in routes if run(r, "get-state") == (0, "recovery")]
    if len(initial) != 1:
        raise SystemExit("Expected exactly one active TWRP route")
    proof = checked(initial[0], "shell",
        "set -e; id -u; getprop ro.twrp.version; getprop ro.boot.serialno; "
        "getprop ro.boot.slot_suffix; cat /proc/sys/kernel/random/boot_id; "
        "sha256sum /dev/block/by-name/recovery_a /dev/block/by-name/dtbo_a /dev/block/by-name/boot_a",
        timeout=15).splitlines()
    assert proof[:4] == ["0", "3.7.1_12-0", serial, "_a"]
    assert [s.split()[0] for s in proof[5:]] == [original_recovery, original_dtbo, "123f86d1650656ad2581687d59d5bc587b3948d6852ed8e667415dc501833626"]
    checked(initial[0], "reboot", "bootloader")
    if not fastboot_ready():
        raise SystemExit("Bootloader did not reappear before any write")
    for key, value in (("is-userspace", "no"), ("product", "spinel"),
                       ("serialno", serial), ("current-slot", "a"), ("unlocked", "yes"),
                       ("battery-soc-ok", "yes"), ("snapshot-update-status", "none"),
                       ("slot-unbootable:a", "no")):
        assert getvar(key) == value, key
    assert int(getvar("partition-size:boot_a"), 0) == 100663296
    assert int(getvar("battery-voltage")) >= 3700 and int(getvar("slot-retry-count:a")) >= 2
    result = checked(fb, "flash", "boot_a", str(candidate), timeout=65)
    assert re.search(r"Writing 'boot_a'.*OKAY", result)
    print("Wrote verified 4.19 control to boot_a. Original TWRP remains available in recovery_a.", flush=True)
    checked(fb, "reboot")
    started = time.monotonic()
    disappeared = False
    while time.monotonic() - started < 75:
        code, listing = run([fastboot], "devices")
        if code == 0 and not listing:
            disappeared = True
        if disappeared and code == 0 and listing.split() == [serial, "fastboot"]:
            required = (getvar("is-userspace"), getvar("current-slot"), getvar("product"), getvar("serialno"))
            if required == ("no", "a", "spinel", serial):
                elapsed = time.monotonic() - started
                print(f"Returned to bootloader in {elapsed:.2f}s. Marker unobserved.", flush=True)
                (out / "result.txt").write_text(f"fastboot_return_seconds={elapsed:.3f}\nmarker=unobserved\n")
                raise SystemExit(2)
        for channel in routes:
            code, state = run(channel, "get-state", timeout=2)
            if code or state not in ("device", "recovery"):
                continue
            _, details = run(channel, "shell",
                "getprop ro.boot.serialno; getprop ro.boot.slot_suffix; getprop ro.twrp.version; "
                "getprop ro.boot.tb371fc_boot_probe; cat /proc/sys/kernel/random/boot_id; "
                "cat /proc/version; cat /proc/cmdline", timeout=7)
            lines = details.splitlines()
            if len(lines) >= 7 and lines[:2] == [serial, "_a"] and lines[4] != proof[4]:
                (out / "adb-state.txt").write_text(details + "\n", encoding="utf8")
                marker = probe in lines[-1].split() and lines[3] == "199"
                elapsed = time.monotonic() - started
                print(f"ADB came up at {elapsed:.2f}s, boot_a marker={marker}", flush=True)
                try:
                    import hashlib
                    import struct
                    data = subprocess.check_output([*channel, "exec-out", "cat", "/sys/firmware/fdt"], timeout=10)
                    if not 40 < len(data) < 8 * 1024 * 1024 or struct.unpack_from(">II", data) != (0xD00DFEED, len(data)):
                        raise RuntimeError("Incomplete runtime FDT")
                    with (out / "runtime.dtb").open("xb") as handle:
                        handle.write(data)
                    digest = hashlib.sha256(data).hexdigest()
                    (out / "runtime.sha256").write_text(f"{digest}  runtime.dtb\n")
                    splash = checked(channel, "shell", "dmesg | grep -E 'TB371FC_STOCK_SPLASH|invalid adr on pipe|cont_splash enabled|splash memory smmu map failed'", timeout=6)
                    (out / "early-scanout.txt").write_text(splash + "\n", encoding="utf8")
                    print(splash, flush=True)
                    iomem = checked(channel, "shell", "cat /proc/iomem", timeout=4)
                    (out / "runtime-iomem.txt").write_text(iomem + "\n", encoding="utf8")
                finally:
                    checked(channel, "reboot", "bootloader")
                if not fastboot_ready():
                    raise RuntimeError("ADB reboot did not return to bootloader")
                assert getvar("serialno") == serial and getvar("current-slot") == "a"
                (out / "result.txt").write_text(f"authenticated_adb_seconds={elapsed:.3f}\nmarker={marker}\n"
                    f"returned_fastboot=True\n")
                raise SystemExit(0 if marker else 3)
        time.sleep(.7)
    (out / "result.txt").write_text("No verified ADB or automatic Fastboot return in 75 s\n")
    raise SystemExit(4)