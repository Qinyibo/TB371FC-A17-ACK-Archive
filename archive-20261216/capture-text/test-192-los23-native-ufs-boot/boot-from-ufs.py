import hashlib
import json
from pathlib import Path
import re
import subprocess
import time
from datetime import datetime, timezone

out = Path(__file__).resolve().parent
serial = "TB371FC-UNIT-A"
adb = "E:/android-sdk/platform-tools/adb.exe"
fastboot = "D:/TB371FC/platform-tools/fastboot.exe"
fb = [fastboot, "-s", serial]
ports = (5037, 5038, 5039)
origin_twrp = "18a14c4d-64b5-4d8e-b540-759ef75607be"
boot_a_original = "6f77311bff0f41c2e07e0d377c55c9601f8f3c805813dc2f755a1f2a106d089e"
recovery_a_original = "2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7"
vbmeta_a_original = "5faf802f3d821512505c42a9fa0dba5b969f135fd5ec3bf6686e8448e741a169"
vbmeta_system_original = "848f04a7cf01cbfc68640ece4895e1aa00c6ba5cbf385c81b395f51da0829fef"
candidate = Path("D:/capture/test-185-ack-ufs-data-preflight/native-boot/boot.img")
candidate_digest = "f219047f141406d9e7742b558aab0bdc7e7c6901d1aefa0efb4a561442fbabec"
old_boot = Path("D:/TB371FC-release/.patch_cache_v142/boot_a-kb53-ksu33055.img")
recovery_capacity = 104857600
boot_capacity = 100663296

with (out / "native-normal-boot.jsonl").open("x", encoding="utf-8", buffering=1) as log:
    def note(kind, **fields):
        log.write(json.dumps(dict(kind=kind, utc=datetime.now(timezone.utc).isoformat(),
                                  monotonic=time.monotonic(), **fields)) + "\n")

    def run(cmd, *args, timeout=4):
        try:
            process = subprocess.run([*cmd, *args], capture_output=True, text=True, errors="replace",
                                     timeout=timeout, check=False)
            result = process.returncode, (process.stdout + process.stderr).strip()
        except subprocess.TimeoutExpired:
            result = 124, ""
        note("command", command=cmd, args=args, code=result[0], output=result[1])
        return result

    def checked(cmd, *args, timeout=4):
        status, content = run(cmd, *args, timeout=timeout)
        if status:
            raise RuntimeError(f"{args}: {status} {content}")
        return content

    def flash_var(name):
        content = checked(fb, "getvar", name)
        values = re.findall(rf"(?m)^{re.escape(name)}:\s*(\S+)", content)
        if len(values) != 1:
            raise RuntimeError(f"Cannot identify {name}: {content}")
        return values[0]

    def prove(path, size, sha):
        with path.open("rb") as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        if path.stat().st_size != size or actual != sha:
            raise RuntimeError(f"Unverified file: {path}")
        note("host-image", path=str(path), bytes=size, sha256=sha)

    def save_device(acmd, path, command, timeout=15):
        try:
            result = subprocess.run([*acmd, "shell", command], capture_output=True, timeout=timeout)
            path.write_bytes(result.stdout + result.stderr)
            note("saved-device", path=str(path), code=result.returncode)
        except subprocess.TimeoutExpired:
            note("device-command-timeout", path=str(path))

    required = {
        "system": "PASS system_a bytes=1735544832 sha256=688c8152d360d0895142d538e83107a4445abfefacc57ef1df8eff0ecddfa4c9",
        "vendor": "PASS vendor_a bytes=541409280 sha256=f0aa7f96c915b6d01731d05f4722cba157a06dbbb1970550b9fb24b7b1886c76",
    }
    for name, marker in required.items():
        if marker not in (out / f"install-{name}.log").read_text(encoding="utf-8-sig"):
            raise RuntimeError(f"Missing successful UFS readback for {name}")

    prove(candidate, 51593216, candidate_digest)
    prove(old_boot, boot_capacity, boot_a_original)
    recovery_adb = None
    for port in ports:
        channel = [adb, "-P", str(port), "-s", serial]
        if run(channel, "get-state") == (0, "recovery"):
            recovery_adb = channel
            break
    if recovery_adb is None:
        raise RuntimeError("Independent recovery ADB unavailable")

    status = checked(recovery_adb, "shell",
                     "set -e; getprop ro.twrp.version; getprop ro.boot.serialno; "
                     "getprop ro.boot.slot_suffix; id -u; cat /proc/sys/kernel/random/boot_id; "
                     "sha256sum /dev/block/by-name/boot_a /dev/block/by-name/recovery_a "
                     "/dev/block/by-name/vbmeta_a /dev/block/by-name/vbmeta_system_a", timeout=15).splitlines()
    if status[:5] != ["3.7.1_12-0", serial, "_a", "0", origin_twrp] or [x.split()[0] for x in status[5:]] != [
        boot_a_original, recovery_a_original, vbmeta_a_original, vbmeta_system_original
    ]:
        raise RuntimeError(f"Independent recovery base differs: {status}")

    checked(recovery_adb, "reboot", "bootloader")
    deadline = time.monotonic() + 25
    while time.monotonic() < deadline:
        if run(fb, "getvar", "is-userspace", timeout=2)[0] == 0:
            break
        time.sleep(.35)
    else:
        raise RuntimeError("Bootloader did not return")

    expected = {"is-userspace": "no", "product": "spinel", "serialno": serial, "unlocked": "yes",
                "current-slot": "a", "battery-soc-ok": "yes", "snapshot-update-status": "none",
                "slot-unbootable:a": "no"}
    for var, value in expected.items():
        if flash_var(var) != value:
            raise RuntimeError(f"Unexpected fastboot {var}")
    if (int(flash_var("partition-size:boot_a"), 0) != boot_capacity or
        int(flash_var("partition-size:recovery_a"), 0) != recovery_capacity or
        int(flash_var("battery-voltage")) < 3700 or int(flash_var("slot-retry-count:a")) < 2):
        raise RuntimeError("Unverified capacity, retry counter, or battery")
    flash = checked(fb, "flash", "boot_a", str(candidate), timeout=75)
    if not re.search(r"Writing 'boot_a'.*OKAY", flash):
        raise RuntimeError("boot_a write unconfirmed")
    if flash_var("current-slot") != "a" or flash_var("slot-unbootable:a") != "no":
        raise RuntimeError("Unexpected A-slot state after boot write")
    (out / "boot-a-flash.txt").write_text(flash, encoding="utf-8")
    print("boot_a written; system_a and vendor_a readbacks verified", flush=True)

    checked(fb, "reboot")
    origin = time.monotonic()
    note("normal-reboot-accepted")
    next_android = 0
    seen_absent = False
    android = None
    last = None
    previous_boot = None
    while time.monotonic() - origin < 180:
        now = time.monotonic()
        _, devices = run([fastboot], "devices", timeout=2)
        if not devices:
            seen_absent = True
        elif seen_absent and f"{serial}\t fastboot" in devices:
            if flash_var("is-userspace") == "no" and flash_var("product") == "spinel":
                note("returned-bootloader", elapsed=round(now-origin, 3),
                     slot=flash_var("current-slot"), retries=flash_var("slot-retry-count:a"))
                print(f"Returned to bootloader after {now-origin:.1f}s", flush=True)
                break
        for port in ports:
            route = [adb, "-P", str(port), "-s", serial]
            state, status = run(route, "get-state", timeout=2)
            observed = "unauthorized" if "unauthorized" in status else status
            if (observed, state) != last and observed in ("device", "unauthorized", "recovery"):
                note("usb-state", port=port, status=observed)
                print(f"ADB {port}: {observed}", flush=True)
                last = (observed, state)
            if state == 0 and status == "device":
                android = route
                break
            if state == 0 and status == "recovery":
                save_device(route, out / "unexpected-recovery.log",
                            "getprop; cat /tmp/recovery.log; cat /proc/mounts")
                note("returned-recovery", port=port)
                raise SystemExit(3)
        if android and now >= next_android:
            next_android = now + 6
            status, snapshot = run(android, "shell",
                                   "echo boot_completed=$(getprop sys.boot_completed); "
                                   "echo boot_id=$(cat /proc/sys/kernel/random/boot_id); "
                                   "getprop ro.build.fingerprint; getprop ro.boot.slot_suffix; "
                                   "getprop ro.build.version.release; cat /proc/mounts")
            if status == 0:
                fields = snapshot.splitlines()
                if len(fields) >= 2 and fields[1].startswith("boot_id=") and fields[1] != previous_boot:
                    previous_boot = fields[1]
                    save_device(android, out / "first-android-state.txt",
                                "getprop; cat /proc/mounts; cat /proc/uptime; dmesg")
                    save_device(android, out / "first-logcat.txt", "logcat -d -b all -t 1200")
                if fields and fields[0] == "boot_completed=1":
                    (out / "boot-completed-state.txt").write_text(snapshot + "\n", encoding="utf-8")
                    save_device(android, out / "boot-completed-logcat.txt", "logcat -d -b all -t 2500")
                    note("boot-completed", elapsed=round(now-origin, 3))
                    print(f"Android boot_completed=1 at {now-origin:.1f}s", flush=True)
                    break
            else:
                android = None
        time.sleep(1.75)
    else:
        note("no-terminal-state", observed_adb=previous_boot is not None)
        print("180s observation expired without boot completion or verified Fastboot return", flush=True)
