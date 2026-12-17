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
base_fastboot = ["D:/TB371FC/platform-tools/fastboot.exe"]
fastboot = base_fastboot + ["-s", serial_no]
candidate = out.parent / "test-201.img"
rollback = Path("<HOST-HOME>/Documents/Codex/2026-11-20/new-chat-6/outputs/"
                "tb371fc-overnight-20261128/run-a-001/recovery-original.img")

with (out / "events.jsonl").open("x", encoding="utf8", buffering=1) as events, \
     (out / "cdc.bin").open("xb", buffering=0) as raw, \
     (out / "cdc.log").open("x", encoding="utf8", buffering=1) as lines:
    start = time.monotonic()
    def note(event, **info):
        row = dict(utc=datetime.now(timezone.utc).isoformat(), monotonic_s=round(time.monotonic()-start,3),
                   event=event, **info)
        events.write(json.dumps(row, ensure_ascii=False) + "\n")

    def call(command, timeout):
        try:
            result = subprocess.run(command, capture_output=True, timeout=timeout)
            code, data = result.returncode, result.stdout + result.stderr
        except subprocess.TimeoutExpired as exc:
            code, data = 124, (exc.stdout or b"") + (exc.stderr or b"")
        text = data.decode("utf8", "replace").strip()
        note("fastboot", args=command[1:], code=code, output=text)
        return code, text

    def value(name):
        code, output = call(fastboot + ["getvar", name], 3)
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

    check_file(candidate, 80211968, "d1f59992f95da4d4896a056d7267b51a1051cb896a9b5d98cf3ee1c35e39c98c")
    check_file(rollback, 104857600, "2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7")
    if any(p.vid == 0x1d6b and p.pid == 0x0104 for p in list_ports.comports()):
        raise RuntimeError("A diagnostic CDC port is already running")
    code, listing = call(base_fastboot + ["devices"], 3)
    if code or listing.split() != [serial_no, "fastboot"]:
        raise RuntimeError("Expected only the authorized tablet")
    for key, expected in (("product","spinel"),("serialno",serial_no),("current-slot","a"),
                          ("is-userspace","no"),("unlocked","yes"),("battery-soc-ok","yes"),
                          ("snapshot-update-status","none")):
        if value(key) != expected:
            raise RuntimeError(f"Unexpected {key}")
    if int(value("partition-size:recovery_a"), 16) != 104857600 or int(value("partition-size:boot_a"), 16) != 100663296 or int(value("battery-voltage")) < 3700:
        raise RuntimeError("Recovery size or voltage failed")
    before = {key: value(key) for key in ("slot-retry-count:a", "slot-unbootable:a", "slot-successful:a")}
    note("slot-before-flash", **before)
    if before["slot-unbootable:a"] != "no" or int(before["slot-retry-count:a"]) < 2:
        raise RuntimeError(f"A slot not available: {before}")
    note("capture-armed")
    code, output = call(fastboot + ["flash","boot_a",str(candidate)], 45)
    if code or not re.search(r"Writing 'boot_a'.*OKAY", output):
        raise RuntimeError(f"Recovery write unconfirmed: {output}")
    print("Wrote the staged UFS read-only diagnostic to boot_a only", flush=True)
    before_boot = {key: value(key) for key in ("slot-retry-count:a", "slot-unbootable:a", "slot-successful:a")}
    note("slot-before-boot", **before_boot)
    if before_boot["slot-unbootable:a"] != "no" or int(before_boot["slot-retry-count:a"]) < 2:
        raise RuntimeError(f"Flash changed A-slot availability: {before_boot}")
    code, output = call(fastboot + ["reboot"], 3)
    if code and "OKAY" not in output:
        raise RuntimeError(f"Recovery boot request failed: {output}")
    boot_start = time.monotonic()
    port = None
    incomplete = b""
    next_check = 0
    saw_disconnect = False
    pass_marker = False
    r108 = b""
    trigger_sent = False
    erofs = set()
    returned = False
    observation_deadline = boot_start + 160
    try:
        while time.monotonic() < observation_deadline:
            now = time.monotonic()
            if now >= next_check:
                next_check = now + 1
                matches = [p for p in list_ports.comports() if p.vid == 0x1d6b and p.pid == 0x0104]
                if len(matches) > 1:
                    raise RuntimeError("Multiple possible CDC ports")
                if port is None and matches:
                    try:
                        port = serial.Serial(matches[0].device, 115200, timeout=.09)
                    except serial.SerialException as error:
                        note("cdc-open-error", detail=str(error))
                    else:
                        note("cdc-open", port=matches[0].device, hwid=matches[0].hwid)
                if port is None:
                    _, present = call(base_fastboot + ["devices"], 1)
                    if serial_no not in present:
                        saw_disconnect = True
                    if serial_no in present and (saw_disconnect or now - boot_start > 9):
                        returned = value("is-userspace") == "no" and value("product") == "spinel"
                        if returned:
                            note("device-final", slot=value("current-slot"), serial=value("serialno"),
                                 voltage=value("battery-voltage"), tries=value("slot-retry-count:a"),
                                 unbootable=value("slot-unbootable:a"))
                            break
            if port is not None:
                try:
                    data = port.read(port.in_waiting or 1)
                except (OSError, serial.SerialException) as error:
                    note("cdc-disconnected", detail=str(error))
                    port.close()
                    port = None
                    if incomplete:
                        lines.write(incomplete.decode("utf8","replace") + "\n")
                        incomplete = b""
                    continue
                if data:
                    raw.write(data)
                    if not trigger_sent:
                        r108 = (r108 + data)[-2097152:]
                        normalized = r108.replace(b"\r\n", b"\n")
                        if (b"TB371FC-R108-STAGE1" in normalized
                            and b"6.18 handoff ready: waiting for one host trigger" in normalized
                            and b"online CPUs: 0\n" in normalized):
                            port.write(b"TB371FC-LINUX618\n")
                            port.flush()
                            trigger_sent = True
                            note("r108-handoff-trigger")
                            print("R108 confirmed readiness; sent one diagnostic handoff trigger", flush=True)
                    incomplete += data
                    *complete, incomplete = incomplete.split(b"\n")
                    for line in complete:
                        text = line.decode("utf8", "replace").rstrip("\r")
                        lines.write(text + "\n")
                        if "TB371FC_NATIVE_UFS" in text:
                            note("ufs-probe", line=text)
                            print(text, flush=True)
                        for name in ("system_a", "vendor_a"):
                            if f"installed {name} EROFS prefix verified" in text:
                                erofs.add(name)
                        if "PASS all five A-slot filesystems" in text and erofs == {"system_a", "vendor_a"}:
                            pass_marker = True
            else:
                time.sleep(.12)
    finally:
        if port is not None:
            port.close()
        if incomplete:
            lines.write(incomplete.decode("utf8","replace") + "\n")
    print(f"201 completed probe={pass_marker} returned_fastboot={returned}", flush=True)
    if not returned or not pass_marker:
        raise SystemExit(1)
