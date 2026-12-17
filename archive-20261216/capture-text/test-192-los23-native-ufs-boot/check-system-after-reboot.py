import json
from pathlib import Path
import subprocess
import time
from datetime import datetime, timezone

folder = Path(__file__).resolve().parent
adb = "E:/android-sdk/platform-tools/adb.exe"
fb = ["D:/TB371FC/platform-tools/fastboot.exe", "-s", "TB371FC-UNIT-A"]
serial = "TB371FC-UNIT-A"
boot_id = "6480dd2b-dea3-42cd-a96a-3a72e61a7b68"
base = [adb, "-P", "5037", "-s", serial]
with (folder / "system-new-recovery.jsonl").open("x", encoding="utf-8", buffering=1) as log:
    def run(command, *args, timeout=4):
        try:
            result = subprocess.run([*command, *args], capture_output=True, text=True, errors="replace", timeout=timeout)
            status, text = result.returncode, (result.stdout + result.stderr).strip()
        except subprocess.TimeoutExpired:
            status, text = 124, ""
        log.write(json.dumps(dict(utc=datetime.now(timezone.utc).isoformat(),
                                  monotonic=time.monotonic(), cmd=command,
                                  args=args, status=status, output=text)) + "\n")
        return status, text

    def checked(command, *args, timeout=4):
        status, result = run(command, *args, timeout=timeout)
        if status:
            raise RuntimeError(f"{args}: {result}")
        return result

    assert checked(base, "get-state") == "recovery"
    assert checked(base, "shell", "getprop ro.twrp.version; getprop ro.boot.slot_suffix; "
                                  "getprop ro.boot.serialno; id -u; cat /proc/sys/kernel/random/boot_id").splitlines() == [
        "3.7.1_12-0", "_a", serial, "0", boot_id
    ]
    checked(base, "reboot", "bootloader")
    deadline = time.monotonic() + 25
    while time.monotonic() < deadline:
        code, output = run(fb, "getvar", "product", timeout=2)
        if code == 0 and "product: spinel" in output:
            break
        time.sleep(.35)
    else:
        raise RuntimeError("Bootloader did not return")
    for name, expected in (("serialno", serial), ("current-slot", "a"), ("is-userspace", "no")):
        assert f"{name}: {expected}" in checked(fb, "getvar", name)
    checked(fb, "reboot", "recovery")
    deadline = time.monotonic() + 50
    route = None
    while time.monotonic() < deadline and route is None:
        for port in (5037, 5038, 5039):
            cmd = [adb, "-P", str(port), "-s", serial]
            if run(cmd, "get-state", timeout=2) == (0, "recovery"):
                route = cmd
                break
        if route is None:
            time.sleep(.7)
    if route is None:
        raise RuntimeError("Independent TWRP unavailable")
    identity = checked(route, "shell", "getprop ro.twrp.version; getprop ro.boot.slot_suffix; "
                                       "getprop ro.boot.serialno; id -u; cat /proc/sys/kernel/random/boot_id")
    values = identity.splitlines()
    assert values[:4] == ["3.7.1_12-0", "_a", serial, "0"] and values[4] != boot_id
    result = checked(route, "shell", "set -eu; set -o pipefail; "
                     "sha256sum /dev/block/by-name/recovery_a; "
                     "dd if=/dev/block/by-name/super bs=4096 count=512 status=none | sha256sum; "
                     "dd if=/dev/block/mapper/system_a bs=4096 count=423717 status=none | sha256sum; "
                     "dd if=/dev/block/by-name/super bs=4096 skip=8192 count=423717 status=none | sha256sum; "
                     "sha256sum /dev/block/mapper/vendor_a", timeout=35)
    print(identity, result, sep="\n", flush=True)
    observed = [line.split()[0] for line in result.splitlines()]
    expected = [
        "2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7",
        "e997550814fc5ecca347a97930d953152a8fa97d8b050411166044008c66c4df",
        "688c8152d360d0895142d538e83107a4445abfefacc57ef1df8eff0ecddfa4c9",
        "688c8152d360d0895142d538e83107a4445abfefacc57ef1df8eff0ecddfa4c9",
        "69d0d33d3b2fc9fe95674693f4d5f51140fcb51e0ca4072018d8e7600ad32a65",
    ]
    (folder / "system-after-reboot.txt").write_text(f"Port {route[2]}\n{identity}\n{result}\n", encoding="utf-8")
    if observed != expected:
        raise SystemExit("Fresh TWRP block readback mismatch. Vendor stays untouched.")
    with (folder / "install-system.log").open("a", encoding="utf-8") as record:
        record.write("\nPASS system_a bytes=1735544832 sha256=" + observed[2] + " (fresh recovery, mapper and physical range)\n")