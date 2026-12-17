import json
from pathlib import Path
import runpy
import subprocess
import sys
import time

root = Path(sys.argv[1])
out = Path("D:/capture/test-178-ack-host-ready-short-live-aux")
ops = runpy.run_path(root / "scripts/tb371fc-ack-screen-cycle.py")
shell = ops["shell"]
shell.__globals__["ADB"][2] = "5037"
deadline = time.monotonic() + 420
boot = None
patched = set()

with (out / "boot-qualification.txt").open("x", encoding="utf-8", buffering=1) as log:
    def note(label, result):
        print(label, file=log)
        print(result if result is not None else "(no response)", file=log)

    while time.monotonic() < deadline:
        if boot is None:
            adb = shell.__globals__["ADB"][0]
            port = None
            for candidate in ("5037", "5038", "5039"):
                result = subprocess.run([adb, "-P", candidate, "devices"], capture_output=True, text=True, timeout=4)
                if "TB371FC-LINUX618-DIAG	device" in result.stdout:
                    port = candidate
                    break
            if port is None:
                time.sleep(1)
                continue
            shell.__globals__["ADB"][2] = port
            (out / "adb-port.txt").write_text(port + "\n")
        status = shell(ops["IDENTITY"] + r"""
test "$(cat /sys/block/loop0/loop/backing_file)" = /system.raw
test "$(cat /sys/block/loop1/loop/backing_file)" = /vendor.raw
cat /proc/sys/kernel/random/boot_id
cat /proc/uptime
getprop sys.boot_completed
""")
        if not status:
            time.sleep(2)
            continue
        lines = status.splitlines()
        if boot is None:
            boot = lines[0]
            note("authenticated Android boot", status)
        if lines[0] != boot:
            raise SystemExit("Boot ID changed")
        checked = f'test "$(cat /proc/sys/kernel/random/boot_id)" = {boot}\n'
        for name in ("PDB", "LIGHTS"):
            if name not in patched:
                response = shell("set -eu\n" + checked + ops[name])
                if response:
                    note(name, response)
                    patched.add(name)
        if len(lines) >= 3 and lines[2] == "1" and patched == {"PDB", "LIGHTS"}:
            snapshot = shell("set -eu\n" + checked + r"""
settings put system screen_off_timeout 1200000
cat /proc/sys/kernel/random/boot_id /proc/uptime
for key in sys.boot_completed ro.adb.secure init.svc.wpa_supplicant; do echo "$key=$(getprop "$key")"; done
settings get system screen_off_timeout
cat /sys/devices/system/cpu/online
for f in /sys/class/block/mmcblk*; do [ ! -e "$f" ] || printf "%s\n" "$f"; done
blockdev --getsize64 /dev/block/loop2
df -k /data
for l in loop0 loop1 loop2 loop3; do echo "$l"; cat /sys/block/$l/loop/backing_file /sys/block/$l/ro; done
awk '$1 ~ /loop[0123]$/ || $4 == "erofs" {print}' /proc/mounts
for n in /sys/class/drm/card*-DSI-*/status /sys/class/drm/card*-DSI-*/modes /sys/class/backlight/*/actual_brightness; do
    if [ -f "$n" ]; then echo "$n"; head -n 4 "$n"; fi
done
grep NVTCapacitiveTouchScreen /proc/bus/input/devices || :
cat /sys/class/power_supply/mm8013/{capacity,voltage_now,current_now,status}
""", timeout=12)
            note("boot completed, RAM loops, display and power", snapshot)
            if not snapshot:
                raise SystemExit("Qualification snapshot failed")
            break
        time.sleep(2)
    else:
        raise SystemExit("Timed out waiting for authenticated Android")