"""Read authenticated Android boot evidence and return before the known idle window."""

from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import time


out = Path(__file__).resolve().parent
adb = ["D:/TB371FC/platform-tools/adb.exe", "-P", "5037", "-s", "TB371FC-LINUX618-DIAG"]
identity = "getprop ro.boot.serialno; getprop ro.boot.slot_suffix; getprop ro.adb.secure; getprop ro.build.version.sdk; uname -r"
expected = ["TB371FC-UNIT-A", "_a", "1", "36", "6.18.65-tb371fc-android16-firststage"]
sample = "cat /proc/uptime; printf 'completed='; getprop sys.boot_completed; printf 'mode='; getprop ro.boot.mode"
evidence = (
    "cat /proc/uptime; cat /proc/sys/kernel/random/boot_id; "
    "getprop ro.boot.dtbo_idx; getprop ro.boot.verifiedbootstate; getenforce; "
    "printf 'overlay_marker='; tr -d '\\000' </proc/device-tree/chosen/tb371fc,dtbo-control; echo; "
    "printf 'completed='; getprop sys.boot_completed; printf 'bootanim='; getprop init.svc.bootanim; "
    "grep -E ' /(system|vendor|data|metadata) ' /proc/mounts; "
    "pidof system_server; dumpsys activity activities | grep -m 2 ResumedActivity; "
    "ls -l /dev/dri; for f in /sys/class/drm/card*-DSI-*/status /sys/class/drm/card*-DSI-*/modes; do cat $f; done; "
    "getprop init.svc.surfaceflinger; getprop init.svc.hwcomposer"
)


def run(*args, timeout=4):
    try:
        value = subprocess.run(adb + list(args), capture_output=True, encoding="utf8", errors="replace", timeout=timeout)
        return value.returncode, value.stdout, value.stderr
    except subprocess.TimeoutExpired:
        return 124, "", "timeout"


with (out / "adb-live.jsonl").open("x", encoding="utf8", buffering=1) as log:
    def record(event, **fields):
        log.write(json.dumps(dict(utc=datetime.now(timezone.utc).isoformat(), monotonic_s=time.monotonic(), event=event, **fields)) + "\n")

    deadline = time.monotonic() + 185
    captured_dt = False
    while time.monotonic() < deadline:
        code, output, error = run("shell", identity)
        if code:
            time.sleep(2)
            continue
        if output.splitlines() != expected:
            record("identity-mismatch", actual=output, error=error)
            break
        if not captured_dt:
            captured_dt = True
            command = (
                "cat /proc/uptime; printf 'compatible='; tr '\\000' ' ' </proc/device-tree/compatible; echo; "
                "printf 'model='; tr '\\000' ' ' </proc/device-tree/model; echo; "
                "getprop ro.boot.dtbo_idx; cat /proc/cmdline; "
                "dmesg | grep -iE 'UBWC|msm-mdss|msm_dpu|msm_dsi|ktz8866|nt36523|TB371FC_NATIVE|CDC host absent|QCA6390 mac80211|spunvm|dm-2,target=/system|dm-4,target=/vendor|init first stage|init second stage'"
            )
            code, output, error = run("shell", command)
            (out / "runtime-dt-and-drm.txt").write_text(output + error, encoding="utf8")
            record("runtime-dt", code=code)
            try:
                fdt = subprocess.run(adb + ["exec-out", "cat", "/sys/firmware/fdt"], capture_output=True, timeout=4)
                if fdt.returncode == 0 and fdt.stdout[:4] == b"\xd0\x0d\xfe\xed" and len(fdt.stdout) <= 2 * 1024 * 1024:
                    (out / "runtime-fdt.dtb").write_bytes(fdt.stdout)
                    record("runtime-fdt", bytes=len(fdt.stdout))
                else:
                    record("runtime-fdt-unavailable", code=fdt.returncode)
            except subprocess.TimeoutExpired:
                record("runtime-fdt-timeout")
        code, output, error = run("shell", sample)
        record("authenticated-sample", code=code, result=output, error=error)
        if code:
            time.sleep(2)
            continue
        try:
            uptime = float(output.split()[0])
        except (ValueError, IndexError):
            record("unexpected-uptime", result=output)
            time.sleep(2)
            continue
        complete = "completed=1" in output.splitlines()
        if not complete and uptime < 82:
            time.sleep(2)
            continue
        code, output, error = run("shell", evidence, timeout=6)
        (out / "android-boot-evidence.txt").write_text(output + error, encoding="utf8")
        record("evidence", boot_complete=complete, uptime=uptime, code=code)
        if complete:
            storage = (
                "id; getprop ro.crypto.state; getprop ro.crypto.type; getprop ro.crypto.metadata.enabled; "
                "getprop sys.user.0.ce_available; grep -E ' /(data|metadata) ' /proc/mounts; "
                "ls -l /dev/block/by-name/userdata /dev/block/by-name/metadata; "
                "for i in /sys/class/block/sd*/ro; do read -r ro < $i; [ $ro = 0 ] && echo $i; done; "
                "for d in /sys/class/block/dm-*/dm/name; do read -r name < $d; "
                "[ $name = userdata ] && ls -l ${d%/dm/name}/slaves; done; "
                "df -k /data /metadata; dumpsys user | grep RUNNING_; "
                "dmesg | grep -iE 'TB371FC_ANDROID_STORAGE|encryptFstab|F2FS-fs|fscrypt|default-key'"
            )
            storage_code, storage_out, storage_error = run("shell", storage, timeout=8)
            (out / "persistent-storage.txt").write_text(storage_out + storage_error, encoding="utf8")
            record("persistent-storage", code=storage_code)
            prior = (out.parent / "initialize" / "fbe-markers.txt").read_text(encoding="ascii").splitlines()
            check = (
                "set -e; cat /proc/sys/kernel/random/boot_id; "
                "test \"$(getprop ro.crypto.state)\" = encrypted; "
                "test \"$(getprop ro.crypto.metadata.enabled)\" = true; "
                "test \"$(getprop sys.user.0.ce_available)\" = true; "
                "test \"$(awk '$2 == \"/metadata\" {print $1}' /proc/mounts)\" = /dev/block/sda11; "
                "data=$(awk '$2 == \"/data\" && $3 == \"f2fs\" {print $1}' /proc/mounts); "
                "test -e /sys/class/block/${data##*/}/slaves/sda15; "
                "sha256sum /data/system_de/0/.tb371fc-276 /data/system_ce/0/.tb371fc-276"
            )
            rc, result, error = run("shell", check, timeout=7)
            (out / "persist-reboot-markers.txt").write_text(result + error, encoding="utf8")
            lines = result.splitlines()
            same_data = rc == 0 and len(lines) == 3 and lines[0] != prior[0] and lines[1:] == prior[1:]
            record("marker-persistence", passed=same_data)
            if same_data:
                import hashlib
                import secrets

                probe = Path("D:/capture/test-243-fbe-live-qualification/fscrypt-policy")
                digest = hashlib.sha256(probe.read_bytes()).hexdigest()
                if digest == "de91b610a61292572afe5aed77546a45c89ca99e02fc56b6184f04fa9867cc74":
                    remote = "/data/local/tmp/tb371fc-276-fscrypt-policy"
                    code, _, _ = run("push", str(probe), remote)
                    if code == 0:
                        cmd = f"chmod 0700 {remote} && {remote}; result=$?; rm -f {remote}; exit $result"
                        status, result, error = run("shell", cmd, timeout=7)
                        (out / "physical-fscrypt-policy.txt").write_text(result + error, encoding="utf8")
                        record("physical-fscrypt-policy", code=status)
                pin_file = Path("D:/TB371FC-local-rollback/TB371FC-UNIT-A-20261205-fbe/test-pin.txt")
                pin = str(100000 + secrets.randbelow(900000))
                with pin_file.open("x", encoding="ascii") as secret:
                    secret.write(pin)
                status, result, error = run("shell", "locksettings", "set-pin", "--user", "0", pin, timeout=14)
                combined = (result + error).replace(pin, "[redacted]")
                (out / "test-pin-set.txt").write_text(combined, encoding="utf8")
                record("test-pin-set", code=status, confirmed=status == 0 and "Pin set" in result)
                run("shell", "sync", timeout=7)
            display = (
                "dumpsys display | grep -m 3 DisplayDeviceInfo; "
                "for f in /sys/class/backlight/*; do "
                "[ -r $f/actual_brightness ] || continue; "
                "printf 'backlight='; readlink -f $f; "
                "printf 'actual='; cat $f/actual_brightness; "
                "printf 'driver='; readlink -f $f/device/driver; "
                "printf 'dt='; readlink -f $f/device/of_node; done; "
                "getevent -pl | grep -E 'add device|NVT|ABS_MT_POSITION'; "
                "grep -E '^MemTotal:|^MemAvailable:' /proc/meminfo; cat /sys/class/net/wlan0/operstate"
            )
            rc, output, error = run("shell", display, timeout=6)
            (out / "display-input-memory.txt").write_text(output + error, encoding="utf8")
            record("display-input-memory", code=rc)
            try:
                shot = subprocess.run(adb + ["exec-out", "screencap", "-p"], capture_output=True, timeout=5)
                if shot.returncode == 0 and shot.stdout[:8] == b"\x89PNG\r\n\x1a\n":
                    (out / "setup-wizard.png").write_bytes(shot.stdout)
                    record("screencap", bytes=len(shot.stdout))
                else:
                    record("screencap-unavailable", code=shot.returncode)
            except subprocess.TimeoutExpired:
                record("screencap-timeout")
        code, output, error = run("reboot", "bootloader", timeout=4)
        record("requested-fastboot", code=code, result=output, error=error)
        break



