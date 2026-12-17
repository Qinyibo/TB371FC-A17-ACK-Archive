"""Time-bounded, private tracefs instance. No active scans or packet capture."""
import subprocess
import sys
import re
from datetime import datetime
cmd = ['set -eu',
'test "$(getprop ro.serialno)" = TB371FC-UNIT-A',
'test "$(cat /proc/sys/kernel/random/boot_id)" = 57dfca7f-236c-40be-b12c-a6f62e87762f',
'test "$(cat /sys/class/drm/card0-DSI-1/dpms)" = Off',
'test "$(cat /sys/class/net/wlan0/operstate)" = up',
'cd /sys/kernel/tracing/instances',
'dir=tb371fc-m3-monitor-$$',
'mkdir "$dir"',
'cleanup() { echo 0 > "$dir/tracing_on"; rmdir "$dir"; }',
'trap cleanup EXIT',
'trap "exit 130" INT TERM HUP',
'echo 0 > "$dir/tracing_on"',
'echo 16 > "$dir/buffer_size_kb"',
'echo boot > "$dir/trace_clock"',
'for e in api_beacon_loss api_connection_loss api_disconnect api_cqm_beacon_loss_notify drv_hw_scan drv_sched_scan_start drv_reconfig_complete api_sched_scan_results; do echo 1 > "$dir/events/mac80211/$e/enable"; done',
'echo 1 > "$dir/tracing_on"',
'echo "START $dir $(cat /proc/uptime)"',
'if timeout 480 cat "$dir/trace_pipe"; then exit 1; else rc=$?; fi',
'test "$rc" = 124',
'echo "END $rc $(cat /proc/uptime) $(cat /sys/class/net/wlan0/operstate) $(cat /sys/class/drm/card0-DSI-1/dpms)"']
p=subprocess.Popen([sys.argv[1],'-s','TB371FC-UNIT-A','shell','-T','; '.join(cmd)],stdout=subprocess.PIPE,text=True)
for line in p.stdout:
    if line.startswith(('START ','END ')): print(datetime.now().isoformat(),line.strip(),flush=True)
    else:
        event=re.search(r'(\d+[.]\d+): ((?:drv|api)_\w+):',line)
        if event: print(*event.groups(),flush=True)
ret=p.wait()
if ret: raise SystemExit(ret)
print("closed",flush=True)
