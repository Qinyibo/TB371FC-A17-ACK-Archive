from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import time

path = Path(__file__).resolve().parent
adb = ["D:/TB371FC/platform-tools/adb.exe", "-P", "5037"]
target = adb + ["-s", "TB371FC-LINUX618-DIAG"]
expect = ["TB371FC-UNIT-A", "_a", "1", "36", "6.18.65-tb371fc-android16-firststage"]

def call(*args, timeout=5):
    try:
        p = subprocess.run(target + list(args), capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return 124, "", "timeout"

def write(row):
    row["utc"] = datetime.now(timezone.utc).isoformat()
    row["monotonic_s"] = time.monotonic()
    file.write(json.dumps(row, ensure_ascii=False) + "\n")

def capture(filename, command):
    rc, output, error = call("shell", command, timeout=8)
    (path / filename).write_text(output + error, encoding="utf-8")
    return rc

identity = ("getprop ro.boot.serialno; getprop ro.boot.slot_suffix; getprop ro.adb.secure; "
            "getprop ro.build.version.sdk; uname -r; cat /proc/sys/kernel/random/boot_id")
sample = r"""
cat /proc/uptime
getprop sys.boot_completed
printf 'device_provisioned='; settings get global device_provisioned
printf 'user_setup_complete='; settings --user 0 get secure user_setup_complete
grep -E '^MemTotal:|^MemAvailable:' /proc/meminfo
grep -E '(^1d3000000-1d7ffffff|System RAM)' /proc/iomem | tail -n 14
grep -iE 'NVT-ts-spi|pm8941|Volume Up' /proc/interrupts
if [ -d /sys/class/ieee80211/phy0 ]; then echo phy0=present; fi
if [ -d /sys/class/net/wlan0 ]; then
    echo wlan0=present
    cat /sys/class/net/wlan0/operstate
    ip -o -4 addr show dev wlan0 scope global
    ip -4 route show table all | awk '$1=="default" && / dev wlan0( |$)/'
fi
"""
boot_id = None
pinged_gateway = None
initial = False
prior_status = None
with (path / "adb-live.jsonl").open("x", encoding="utf-8", buffering=1) as file:
    end = time.monotonic() + 515
    while time.monotonic() < end:
        rc, out, error = call("shell", identity)
        values = out.splitlines()
        state = "transport-unavailable" if rc else ("authenticated" if values[:5] == expect else "identity-mismatch")
        if state != prior_status:
            write({"event": state, "code": rc})
            prior_status = state
        if state == "identity-mismatch":
            break
        if state != "authenticated" or len(values) != 6:
            time.sleep(2)
            continue
        if boot_id is None:
            boot_id = values[5]
        if values[5] != boot_id:
            write({"event":"boot-changed"})
            break
        if not initial:
            capture("display-and-memory.txt",
                    "cat /proc/iomem; cat /proc/meminfo; "
                    "dumpsys display | grep -m 1 'DisplayDeviceInfo'; "
                    "dmesg | grep -Ei '.*memory.*high-memory-guard|phy0 ready|touch ready'")
            initial = True
        rc, output, error = call("shell", sample, timeout=10)
        write({"event":"setup-network-sample","code":rc,"boot_id":boot_id, "sample":output, "error":error})
        if rc == 0 and "inet " in output and "default via " in output:
            from ipaddress import IPv4Address
            gateway = next((line.split()[2] for line in output.splitlines()
                            if line.startswith("default via ")), None)
            if gateway and gateway != pinged_gateway:
                try:
                    address = IPv4Address(gateway)
                except ValueError:
                    pass
                else:
                    rc, out, err = call("shell", "ping", "-I", "wlan0", "-c", "2", "-W", "2", str(address), timeout=7)
                    write({"event":"wlan-gateway-ping","code":rc,"report":out,"error":err, "boot_id":boot_id})
                    if rc == 0:
                        pinged_gateway = gateway
        time.sleep(7)
