"""Read-only WLAN event timing. Auto-remove one private tracefs instance."""
import subprocess,sys,re
from pathlib import Path
from datetime import datetime
macro = 'api_beacon_loss api_connection_loss api_cqm_beacon_loss_notify api_disconnect api_restart_hw drv_sta_state drv_channel_switch drv_reconfig_complete drv_suspend drv_resume drv_hw_scan api_scan_completed drv_sched_scan_start api_sched_scan_results api_sched_scan_stopped'
cfg = 'rdev_disconnect rdev_deauth rdev_disassoc rdev_auth rdev_assoc cfg80211_send_rx_assoc cfg80211_send_assoc_failure cfg80211_ch_switch_notify cfg80211_radar_event rdev_set_power_mgmt rdev_scan cfg80211_scan_done'
body = """set -eu
test "$(getprop ro.serialno)" = TB371FC-UNIT-A
test "$(cat /proc/sys/kernel/random/boot_id)" = 57dfca7f-236c-40be-b12c-a6f62e87762f
test "$(cat /sys/class/drm/card0-DSI-1/dpms)" = Off
test "$(cat /sys/class/net/wlan0/operstate)" = up
cd /sys/kernel/tracing/instances
dir=tb371fc-wifi41-$$
mkdir "$dir"
cleanup() { echo 0 > "$dir/tracing_on"; rmdir "$dir"; }
trap cleanup EXIT
trap "exit 130" INT TERM HUP
echo 0 > "$dir/tracing_on"
echo 16 > "$dir/buffer_size_kb"
echo boot > "$dir/trace_clock"
for event in MAC_LIST; do echo 1 > "$dir/events/mac80211/$event/enable"; done
for event in CFG_LIST; do echo 1 > "$dir/events/cfg80211/$event/enable"; done
echo 1 > "$dir/events/power/suspend_resume/enable"
echo 1 > "$dir/tracing_on"
echo "START $dir $(cat /proc/uptime)"
if timeout 1320 cat "$dir/trace_pipe"; then exit 1; else rc=$?; fi
test "$rc" = 124
echo 0 > "$dir/tracing_on"
awk '/^overrun:|^dropped events:/{n++; total+=$NF}END{print "COUNTERS",n,total+0; if(n!=16||total!=0)exit 1}' "$dir"/per_cpu/cpu*/stats
echo "END $(cat /proc/uptime) $(cat /sys/class/net/wlan0/operstate) $(cat /sys/class/drm/card0-DSI-1/dpms)"
""".replace('MAC_LIST',macro).replace('CFG_LIST',cfg)
p=subprocess.Popen([sys.argv[1],'-s','TB371FC-UNIT-A','shell','-T',body],stdout=subprocess.PIPE,text=True)
out=Path(__file__).with_name('events.log')
with out.open('x',encoding='utf-8') as f:
 def log(*args):
    print(*args,flush=True)
    print(*args,file=f,flush=True)
 for line in p.stdout:
    if line.startswith(('START ','END ','COUNTERS ')):
        log(datetime.now().isoformat(),line.strip())
        continue
    event=re.search(r'(\d+\.\d+): (\w+):',line)
    if event and event.group(2) in macro.split()+cfg.split()+['suspend_resume']:
        transition=re.search(r'state: (\d+->\d+)',line)
        log(*event.groups(),transition[1] if transition else '')
 ret=p.wait()
 log('exit',ret)
 if ret:raise SystemExit(ret)
