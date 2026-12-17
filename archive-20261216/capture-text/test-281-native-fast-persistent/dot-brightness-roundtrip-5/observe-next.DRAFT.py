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
            prior = Path("D:/capture/test-276-persistent-storage-preflight/initialize/fbe-markers.txt").read_text(encoding="ascii").splitlines()
            pin = Path("D:/TB371FC-local-rollback/TB371FC-UNIT-A-20261205-fbe/test-pin.txt").read_text(encoding="ascii")
            if len(pin) != 6 or not pin.isascii() or not pin.isdigit():
                raise RuntimeError("Invalid lab credential format")
            before = (
                "cat /proc/sys/kernel/random/boot_id; getprop sys.user.0.ce_available; "
                "sha256sum /data/system_de/0/.tb371fc-276; "
                "if sha256sum /data/system_ce/0/.tb371fc-276 >/dev/null 2>&1; then "
                "echo ce_readable; else echo ce_blocked; fi"
            )
            status, value, error = run("shell", before, timeout=8)
            (out / "before-credential.txt").write_text(value + error, encoding="utf8")
            lines = value.splitlines()
            protected = (status == 0 and len(lines) == 4 and lines[0] != prior[0] and
                         lines[1] != "true" and lines[2] == prior[1] and lines[3] == "ce_blocked")
            record("credential-before", passed=protected)
            if protected:
                status, value, error = run("shell", "locksettings", "verify", "--user", "0",
                                           "--old", pin, timeout=14)
                (out / "verify-credential.txt").write_text((value + error).replace(pin, "[redacted]"),
                                                           encoding="utf8")
                verified = status == 0 and "Lock credential verified successfully" in value
                record("credential-verified", passed=verified)
                if verified:
                    for _ in range(10):
                        code, value, _ = run("shell", "getprop", "sys.user.0.ce_available")
                        if not code and value.strip() == "true":
                            break
                        time.sleep(0.7)
                    code, value, error = run("shell", "sha256sum", "/data/system_de/0/.tb371fc-276",
                                             "/data/system_ce/0/.tb371fc-276")
                    (out / "after-credential.txt").write_text(value + error, encoding="utf8")
                    record("credential-after", passed=code == 0 and value.splitlines() == prior[1:])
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
        try:
            import re
            prop="cat /sys/class/backlight/panel0-backlight/actual_brightness"
            def actual():
                rc, val, _=run("shell",prop,timeout=3)
                if rc or not val.strip().isdigit():
                    raise RuntimeError("panel actual_brightness unreadable")
                return int(val.strip())
            rc, mode, _=run("shell","settings get system screen_brightness_mode",timeout=3)
            tc, helptext, _=run("shell","cmd display help",timeout=3)
            _, info, _=run("shell","dumpsys display | grep -m 1 'mCachedBrightnessInfo.brightness='",timeout=3)
            match=re.search(r"mCachedBrightnessInfo\.brightness=(0\.[0-9]+)",info)
            if rc or mode.strip()!="0" or "set-brightness BRIGHTNESS" not in helptext.split("reset-brightness-configuration")[0] or not match:
                record("brightness-roundtrip-skipped",reason="manual setting or restorable baseline not confirmed",mode=mode.strip(),mode_rc=rc,help_rc=tc,help_has_syntax="set-brightness BRIGHTNESS" in helptext,baseline_found=bool(match))
            else:
                orig=match.group(1)
                before=actual()
                target=round(float(orig)*0.6,5)
                if not 0.15<=target<=0.45 or not 20<=before<=180:
                    record("brightness-roundtrip-skipped",reason="bounded probe guard",actual=before)
                else:
                    samples=[]
                    restored=[]
                    set_rc=None
                    restore_rc=None
                    try:
                        set_rc, message, err=run("shell","cmd","display","set-brightness",str(target),timeout=4)
                        if set_rc:
                            record("brightness-set-rejected",code=set_rc)
                        else:
                            for _ in range(4):
                                time.sleep(.45)
                                samples.append(actual())
                    finally:
                        restore_rc, _, _=run("shell","cmd","display","set-brightness",orig,timeout=4)
                        for _ in range(4):
                            time.sleep(.45)
                            restored.append(actual())
                        record("brightness-roundtrip",baseline_setting=orig,target_setting=target,before=before,
                               samples=samples,restored=restored,set_rc=set_rc,restore_rc=restore_rc,
                               passed=not set_rc and not restore_rc and len(samples)==4 and samples[-1]<=before-10 and abs(restored[-1]-before)<=1)
        except Exception as exc:
            record("brightness-roundtrip-error",error=type(exc).__name__,detail=str(exc)[:160])
        code, output, error = run("reboot", "bootloader", timeout=4)
        record("requested-fastboot", code=code, result=output, error=error)
        break





