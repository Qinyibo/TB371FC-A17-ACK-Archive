import json,re
from pathlib import Path
p = Path(r"D:\capture\test-132-clean-cmdline-panic")
out = Path(r"D:\capture\_extract-agent-e-132")
events=[]
for line in (p/"events.jsonl").read_text(encoding="utf-8", errors="replace").splitlines():
    if line.strip():
        events.append(json.loads(line))
# print remaining non-progress if needed; focus adb and later usb
for ev in events:
    e=ev.get("event")
    if e in ("adb_attached","adb_detached","adb_devices_visible","adb_lost","adb_snapshot_stalled","snapshot_failing","stream_started","stream_stopped","console_detached","console_loop_error","handshake_marker_seen","handshake_sent","post_loss_window_extended","usb_absent","usb_reappeared","usb_class_changed","capture_finished"):
        print(ev.get("utc"), e, {k:ev[k] for k in ev if k not in ("utc","host_monotonic_ns","event")})

# console context 18700-18780 and last 80 lines + search Kernel panic more loosely near end
lines=list((p/"console-cdc.txt").open(encoding="utf-8", errors="replace"))
print("console_lines", len(lines))
with (out/"console-pstore-context.txt").open("w", encoding="utf-8") as f:
    for i in range(18680, min(18820, len(lines))):
        f.write(f"{i+1}|{lines[i]}")
with (out/"console-tail-200.txt").open("w", encoding="utf-8") as f:
    start=max(0,len(lines)-200)
    for i in range(start,len(lines)):
        f.write(f"{i+1}|{lines[i]}")
print("===== LAST 60 CONSOLE =====")
for i in range(max(0,len(lines)-60), len(lines)):
    print(f"{i+1}|{lines[i].rstrip()[:220]}")

# kmsg last 30
kmsg=(p/"kernel-kmsg.txt").read_text(encoding="utf-8", errors="replace").splitlines()
print("===== LAST 30 KMSG =====")
for l in kmsg[-30:]:
    print(l[:220])
# search kmsg for panic/hang/lockup/sysrq/oops
pat=re.compile(r"panic|Oops|sysrq|lockup|hung_task|watchdog bark|watchdog bite|Restarting|Kernel offset|Call trace", re.I)
print("===== KMSG crash-like =====")
n=0
for i,l in enumerate(kmsg,1):
    if pat.search(l):
        print(f"{i}|{l[:220]}")
        n+=1
        if n>40: 
            print("truncated")
            break
print("kmsg_crashlike_shown", n)
