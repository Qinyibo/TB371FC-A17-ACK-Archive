"""test-210: control experiment - can the bootloader start the STOCK boot image?

boot_a <- stock boot_a.img (100,663,296 B, sha256 6f77311b...), then
fastboot reboot, capture CDC.

Success criterion is NOT a working Android (system_a/vendor_a are still the ACK
candidates): it is simply "does CDC show a kernel booting at all".

Afterwards boot_a is restored to test-206.img.
"""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time
from datetime import datetime, timezone

import serial
from serial.tools import list_ports

out = Path(__file__).resolve().parent
serial_no = "TB371FC-UNIT-A"
fastboot = ["D:/TB371FC/platform-tools/fastboot.exe", "-s", serial_no]

stock = Path("<HOST-HOME>/Documents/Codex/2026-11-28/"
             "lenovo-tb371fc-memory-optimization-rom-rom/work/"
             "TB371FC_ColorOS16_v27_r108_KB53_v1.9.2_KernelSU_FullROM_20261128/"
             "images/boot_a.img")
candidate = Path("D:/capture/test-206-direct-ack-vbmeta-uevents/test-206.img")

with (out / "events.jsonl").open("w", encoding="utf8", buffering=1) as events, \
     (out / "cdc.bin").open("wb", buffering=0) as raw, \
     (out / "cdc.log").open("w", encoding="utf8", buffering=1) as lines:
    start = time.monotonic()

    def note(event, **info):
        rows = dict(utc=datetime.now(timezone.utc).isoformat(),
                    monotonic_s=round(time.monotonic() - start, 3),
                    event=event, **info)
        events.write(json.dumps(rows, ensure_ascii=False) + "\n")

    def call(command, timeout):
        try:
            result = subprocess.run(command, capture_output=True, timeout=timeout)
            code, data = result.returncode, result.stdout + result.stderr
        except subprocess.TimeoutExpired as exc:
            code, data = 124, (exc.stdout or b"") + (exc.stderr or b"")
        text = data.decode("utf8", "replace").strip()
        note("cmd", args=command[1:], code=code, output=text[:400])
        return code, text

    def value(name):
        code, output = call(fastboot + ["getvar", name], 5)
        hits = re.findall(rf"(?m)^{re.escape(name)}:\s*([^\r\n]+)\r?$", output)
        if code or len(hits) != 1:
            raise RuntimeError(f"Could not read {name}: {output}")
        return hits[0].strip()

    def check_file(path, length, expected):
        with path.open("rb") as source:
            actual = hashlib.file_digest(source, "sha256").hexdigest()
        if path.stat().st_size != length or actual != expected:
            raise RuntimeError(f"Unexpected {path}: {actual}")
        note("source-verified", path=str(path), bytes=length, sha256=actual)

    check_file(stock, 100663296,
               "6f77311bff0f41c2e07e0d377c55c9601f8f3c805813dc2f755a1f2a106d089e")
    check_file(candidate, 57110528,
               "fd1c7b398635f598555118f8897344be90b4106daeded12da36b23d04f71b08e")

    if any(p.vid == 0x1d6b and p.pid == 0x0104 for p in list_ports.comports()):
        raise RuntimeError("A diagnostic CDC port is already running")
    code, listing = call(["D:/TB371FC/platform-tools/fastboot.exe", "devices"], 5)
    if code or listing.split() != [serial_no, "fastboot"]:
        raise RuntimeError(f"Expected only the authorized tablet in fastboot: {listing!r}")

    for key, expected in (("product", "spinel"), ("serialno", serial_no),
                          ("current-slot", "a"), ("is-userspace", "no"),
                          ("unlocked", "yes"), ("battery-soc-ok", "yes"),
                          ("snapshot-update-status", "none")):
        if value(key) != expected:
            raise RuntimeError(f"Unexpected {key}={value(key)}")
    if int(value("partition-size:boot_a"), 16) != 100663296:
        raise RuntimeError("boot_a size mismatch")
    voltage = int(value("battery-voltage"))
    if voltage < 3700:
        raise RuntimeError(f"Battery voltage too low: {voltage}")
    note("pre-write-ok", voltage=voltage)

    before = {k: value(k) for k in ("slot-retry-count:a", "slot-unbootable:a",
                                    "slot-successful:a", "current-slot")}
    note("slot-before-flash", **before)
    if before["slot-unbootable:a"] != "no" or int(before["slot-retry-count:a"]) < 3:
        raise RuntimeError(f"A slot not available: {before}")

    note("capture-armed")
    code, output = call(fastboot + ["flash", "boot_a", str(stock)], 300)
    if code or not re.search(r"Writing 'boot_a'.*OKAY", output):
        raise RuntimeError(f"boot_a write unconfirmed: {output}")
    print("boot_a <- STOCK boot_a.img OK", flush=True)

    after = {k: value(k) for k in ("slot-retry-count:a", "slot-unbootable:a",
                                   "slot-successful:a", "current-slot")}
    note("slot-after-flash", **after)
    if after["slot-unbootable:a"] != "no":
        raise RuntimeError(f"Flash marked A unbootable: {after}")

    code, output = call(fastboot + ["reboot"], 10)
    note("reboot-requested", code=code, output=output)

    boot_start = time.monotonic()
    port = None
    incomplete = b""
    next_check = 0.0
    saw_disconnect = False
    cdc_seen = False
    returned = False
    deadline = boot_start + 150
    try:
        while time.monotonic() < deadline:
            now = time.monotonic()
            if now >= next_check:
                next_check = now + 1
                matches = [p for p in list_ports.comports()
                           if p.vid == 0x1d6b and p.pid == 0x0104]
                if len(matches) > 1:
                    raise RuntimeError("Multiple possible CDC ports")
                if port is None and matches:
                    try:
                        port = serial.Serial(matches[0].device, 115200, timeout=.09)
                    except serial.SerialException as error:
                        note("cdc-open-error", detail=str(error))
                    else:
                        cdc_seen = True
                        note("cdc-open", port=matches[0].device)
                        print(f"CDC appeared {now - boot_start:.1f}s after reboot", flush=True)
                if port is None:
                    _, present = call(["D:/TB371FC/platform-tools/fastboot.exe", "devices"], 2)
                    if serial_no not in present:
                        saw_disconnect = True
                    if serial_no in present and (saw_disconnect or now - boot_start > 9):
                        returned = (value("is-userspace") == "no"
                                    and value("product") == "spinel")
                        note("device-final", slot=value("current-slot"),
                             tries=value("slot-retry-count:a"),
                             unbootable=value("slot-unbootable:a"),
                             cdc_seen=cdc_seen, seconds=round(now - boot_start, 1))
                        break
            if port is not None:
                try:
                    data = port.read(port.in_waiting or 1)
                except (OSError, serial.SerialException) as error:
                    note("cdc-disconnected", detail=str(error))
                    port.close()
                    port = None
                    if incomplete:
                        lines.write(incomplete.decode("utf8", "replace") + "\n")
                        incomplete = b""
                    continue
                if data:
                    raw.write(data)
                    incomplete += data
                    *complete, incomplete = incomplete.split(b"\n")
                    for line in complete:
                        text = line.decode("utf8", "replace").rstrip("\r")
                        lines.write(text + "\n")
                        if any(m in text for m in ("Kernel panic", "init: ", "Booting Linux",
                                                   "Linux version", "F2FS", "SELinux",
                                                   "metadata", "Android", "Failed")):
                            note("cdc-line", line=text[:300])
                            print(text[:300], flush=True)
            else:
                time.sleep(.12)
    finally:
        if port is not None:
            port.close()
        if incomplete:
            lines.write(incomplete.decode("utf8", "replace") + "\n")

    print(f"210 result cdc_seen={cdc_seen} returned_fastboot={returned}", flush=True)
