import datetime
import hashlib
import struct
import json
from pathlib import Path
import subprocess
import time

root = Path(__file__).resolve().parent
adb = ["D:/TB371FC/platform-tools/adb.exe", "-P", "5037"]
serial = "TB371FC-LINUX618-DIAG"
target = adb + ["-s", serial]
end = time.monotonic() + 180
last_state = None
boot_id = None
collectors = []
recovery_sent = False
asked_return = False
touch_listening = False
wifi_started = False
fixture_ready = False
probe = (
    "uname -r; cat /proc/sys/kernel/random/boot_id; getprop ro.build.version.sdk; "
    "getprop ro.adb.secure; getprop ro.boot.slot_suffix; cat /proc/uptime; "
    "getprop sys.boot_completed; pidof system_server surfaceflinger"
)
release = r"""
set -eu
expected="$1"
read -r current < /proc/sys/kernel/random/boot_id
[ "$current" = "$expected" ]
count=0
for attr in /sys/class/block/sd*/ro; do
    read -r ro < "$attr"
    [ "$ro" = 1 ]
    count=$((count + 1))
done
[ "$count" = 97 ]
for path in /proc/[0-9]*; do
    [ -r "$path/comm" ] && read -r name < "$path/comm" || continue
    [ "$name" = tb371fc-android ] || continue
    wchan=$(cat "$path/wchan") || continue
    [ "$wchan" = drm_atomic_helper_swap_state ] || continue
    stack=$(cat "$path/stack") || continue
    match=yes
    for symbol in drm_atomic_helper_swap_state drm_atomic_helper_shutdown msm_kms_shutdown device_shutdown kernel_restart __arm64_sys_reboot; do
        case "$stack" in *"$symbol+"*) ;; *) match=no ;; esac
    done
    [ "$match" = yes ] || continue
    printf 'RECOVERY_READY boot=%s proc=%s nodes=%s\n%s\n' "$current" "$path" "$count" "$stack"
    kill -TERM "${path##*/}"
    exit 0
done
exit 3
"""

def invoke(command, timeout=3, input_text=None):
    try:
        result = subprocess.run(command, input=input_text, capture_output=True, timeout=timeout,
                                text=True, encoding="utf-8", errors="replace")
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return 124, "", "timeout"

def launch(name, args):
    stream = (root / name).open("x", encoding="utf-8")
    try:
        process = subprocess.Popen(target + args, stdout=stream, stderr=subprocess.STDOUT)
    finally:
        stream.close()
    collectors.append(process)

with (root / "adb-live.jsonl").open("x", encoding="utf-8", buffering=1) as out:
    def record(event, **details):
        out.write(json.dumps({"utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                              "monotonic_s": time.monotonic(), "event": event, **details}) + "\n")
    try:
        while time.monotonic() < end:
            status, listing, error = invoke(adb + ["devices", "-l"])
            current = (status, listing, error)
            if current != last_state:
                record("usb-adb", code=status, listing=listing, error=error)
                last_state = current
            if not any(row.split()[:2] == [serial, "device"] for row in listing.splitlines()):
                time.sleep(0.5)
                continue
            status, sample, error = invoke(target + ["shell", probe])
            details = sample.splitlines()
            if status != 0 or len(details) < 6:
                record("sample-error", code=status, sample=sample, error=error)
                time.sleep(0.7)
                continue
            if details[0] != "6.18.65-tb371fc-android16-firststage" or details[2:5] != ["36", "1", "_a"]:
                record("device-mismatch", sample=sample)
                break
            if boot_id is None:
                boot_id = details[1]
                splash = (
                    "cat /proc/sys/kernel/random/boot_id; "
                    "dmesg | grep -E 'Linux version|TB371FC_SPLASH_EARLY|log_buf_len|boot-splash@'"
                )
                code, report, error = invoke(target + ["shell", splash], timeout=7)
                (root / "splash-first-adb.txt").write_text(report + error, encoding="utf8")
                record("splash-first-adb", code=code, boot_id=boot_id)
                try:
                    data = subprocess.check_output(target + ["exec-out", "cat", "/sys/firmware/fdt"], timeout=8)
                    if not 40 < len(data) < 8 * 1024 * 1024 or struct.unpack_from(">II", data) != (0xD00DFEED, len(data)):
                        raise ValueError("Incomplete runtime FDT")
                    with (root / "runtime.dtb").open("xb") as handle:
                        handle.write(data)
                    record("runtime-fdt", sha256=hashlib.sha256(data).hexdigest(), bytes=len(data), boot_id=boot_id)
                    code, report, error = invoke(target + ["shell", "cat /proc/cmdline; cat /proc/iomem"], timeout=5)
                    (root / "runtime-addresses.txt").write_text(report + error, encoding="utf8")
                    record("runtime-addresses", status=code)
                except (OSError, ValueError, subprocess.SubprocessError) as exc:
                    record("runtime-fdt-error", error=str(exc))
                lights_result = invoke(target + ["shell", "sh", "-s"], timeout=5, input_text=(root / "lights-probe.sh").read_text())
                (root / "lights-snapshot.txt").write_text(lights_result[1] + lights_result[2], encoding="utf-8")
                launch("crash.log", ["logcat", "-b", "crash", "-v", "threadtime"])
                launch("framework.log", ["logcat", "-b", "all", "-v", "threadtime", "-s",
                                         "AndroidRuntime", "SystemServer", "SystemServiceManager",
                                         "SystemServerTiming", "Watchdog", "ActivityManager", "PersistentDataBlockService"])
            if boot_id != details[1]:
                record("boot-changed", sample=sample)
                break
            record("authenticated-sample", sample=sample)
            if not fixture_ready:
                status, report, error = invoke(target + ["shell", "sh", "-s", "--", boot_id],
                                               timeout=3, input_text=(root / "scratch-pdb-traverse.sh").read_text())
                fixture_ready = status == 0 and "PDB_SCRATCH_TRAVERSE" in report
                record("fixture-traverse", code=status, report=report, error=error)
            uptime = float(details[5].split()[0])
            if not touch_listening:
                find_touch = (
                    'for f in /sys/class/input/event*/device/name; do '
                    'read -r name < "$f" || continue; '
                    'case "$name" in NVTC*|NVT-ts-spi) '
                    'event=${f%/device/name}; echo "/dev/input/${event##*/}";; esac; done'
                )
                code, report, error = invoke(target + ["shell", find_touch], timeout=4)
                path = report.strip()
                if code == 0 and path.startswith("/dev/input/event") and path[16:].isdigit():
                    launch("touch-events.txt", ["shell", "getevent", "-lt", path])
                    touch_listening = True
                    record("touch-listener", path=path, boot_id=boot_id)
            if not wifi_started and len(details) >= 7 and details[6] == "1":
                start_wifi = (
                    "test \"$(getprop ro.boot.serialno)\" = TB371FC-UNIT-A && "
                    "test -d /sys/class/ieee80211/phy0 && "
                    "cmd wifi set-wifi-enabled enabled"
                )
                code, report, error = invoke(target + ["shell", start_wifi], timeout=6)
                record("wifi-enable", code=code, report=report, error=error, boot_id=boot_id)
                wifi_started = True
            if not asked_return and uptime >= 90:
                wifi = (
                    "cat /proc/sys/kernel/random/boot_id; "
                    "ls -1 /sys/class/ieee80211 /sys/class/net; "
                    "for dev in /sys/bus/pci/devices/*; do "
                    "if grep -qx 0x1101 \"$dev/device\"; then readlink \"$dev/driver\"; fi; done; "
                    "getprop init.svc.vendor.wifi_hal_legacy; "
                    "lshal --neat | grep -Ei 'wifi@|supplicant'; "
                    "dmesg | grep -Ei 'ath11k|QCA6390|michael_mic|wlan0' | tail -n 75; "
                    "logcat -d -b all -s WifiVendorHal HalDevMgr WifiNative WificondControl | tail -n 65"
                )
                code, report, error = invoke(target + ["shell", wifi], timeout=10)
                (root / "wifi-state.txt").write_text(report + error, encoding="utf8")
                record("wifi-snapshot", code=code, boot_id=boot_id)
                splash_cmd = (
                    "cat /proc/sys/kernel/random/boot_id; "
                    "dmesg | grep -F TB371FC_SPLASH_EARLY"
                )
                code, report, error = invoke(target + ["shell", splash_cmd], timeout=5)
                (root / "splash-early.txt").write_text(report + error, encoding="utf8")
                record("splash-sample", code=code, boot_id=boot_id)
                keys = invoke(target + ["shell", "sh", "-s"], timeout=9,
                              input_text=(root / "keys-probe.sh").read_text())
                (root / "keys-state.txt").write_text(keys[1] + keys[2], encoding="utf8")
                record("keys-state-probe", code=keys[0], boot_id=boot_id)
                display = (
                    "cat /proc/sys/kernel/random/boot_id; getprop sys.boot_completed; "
                    "for node in /sys/class/drm/card*-DSI-*; do "
                    "echo \"=== $node ===\"; cat \"$node/status\" \"$node/enabled\" \"$node/modes\"; done; "
                    "for state in /sys/kernel/debug/dri/*/state; do "
                    "echo \"=== $state ===\"; cat \"$state\"; done; "
                    "dumpsys display | grep -E 'DisplayDeviceInfo|activeMode|DisplayMode[{]|renderFrameRate' ; "
                    "dumpsys SurfaceFlinger --display-id; "
                    "dmesg | grep -Ei 'drm|panel-novatek|dsi|underflow' | tail -n 180"
                )
                code, report, error = invoke(target + ["shell", display], timeout=10)
                (root / "display-state.txt").write_text(report + error, encoding="utf8")
                record("display-state-probe", code=code, boot_id=boot_id)
                verify = (
                    "getprop ro.boot.serialno; cat /proc/sys/kernel/random/boot_id; "
                    "grep -E ' /vendor | /postinstall | /data ' /proc/mounts; "
                    "ls -l /sys/class/backlight/panel0-backlight/brightness; "
                    "for p in capacity voltage_now temp; do cat /sys/class/power_supply/mm8013/$p; done"
                )
                code, report, error = invoke(target + ["shell", verify], timeout=5)
                record("vendor-mount-and-power", code=code, report=report, error=error)
                if report.splitlines()[:2] == ["TB371FC-UNIT-A", boot_id]:
                    asked_return = True
                    code, report, error = invoke(target + ["reboot", "bootloader"], timeout=5)
                    record("request-return", code=code, report=report, error=error)
            if uptime >= 128 and not recovery_sent:
                status, report, error = invoke(target + ["shell", "sh", "-s", "--", boot_id], timeout=6, input_text=release)
                recovery_sent = "RECOVERY_READY" in report
                record("shutdown-recovery", eligible=recovery_sent, code=status, report=report, error=error)
            time.sleep(2)
    finally:
        for process in collectors:
            if process.poll() is None:
                process.terminate()
            process.wait(timeout=5)