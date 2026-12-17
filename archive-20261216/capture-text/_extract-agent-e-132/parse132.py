import json,re,sys
from pathlib import Path
p = Path(r"D:\capture\test-132-clean-cmdline-panic")
out = Path(r"D:\capture\_extract-agent-e-132")
out.mkdir(exist_ok=True)

# events summary
events = []
for line in (p/"events.jsonl").read_text(encoding="utf-8", errors="replace").splitlines():
    if line.strip():
        events.append(json.loads(line))
interesting = {"capture_started","capture_plan","capture_finished","capture_stopped","adb_first","adb_lost","adb_visible","usb_class_changed","usb_present","usb_absent","post_loss_window_armed","deadline","kmsg_started","device_seen"}
with (out/"events-interesting.jsonl").open("w", encoding="utf-8") as f:
    for ev in events:
        e = ev.get("event","")
        if e != "progress":
            f.write(json.dumps(ev, ensure_ascii=False)+"\n")
print("events_total", len(events))
print("event_types", sorted({ev.get("event") for ev in events}))
for ev in events:
    if ev.get("event") != "progress":
        print(ev.get("utc"), ev.get("event"), {k:ev[k] for k in ev if k not in ("utc","host_monotonic_ns")})

# kmsg stats
kmsg = (p/"kernel-kmsg.txt").read_text(encoding="utf-8", errors="replace").splitlines()
print("kmsg_lines", len(kmsg), "first", kmsg[0][:160] if kmsg else None, "last", kmsg[-1][:160] if kmsg else None)
# parse first/last time field
def kts(line):
    parts=line.split(",")
    if len(parts)>=3 and parts[2].isdigit():
        return int(parts[2])
    return None
times=[kts(l) for l in kmsg]
times=[t for t in times if t is not None]
if times:
    print("kmsg_time_us_first", times[0], "last", times[-1], "span_s", (times[-1]-times[0])/1e6)

# console marker scan writing hits
pat = re.compile(r"TB371FC_PSTORE|Starting kernel|Android Bootloader|Fastboot|Kernel panic|sysrq|reboot:|Watchdog bite|Watchdog bark|Restarting system|ramo|pstore|9e40|PSTORE_|panic not syncing|Triggering crash|sysrq_always", re.I)
hits=[]
with (p/"console-cdc.txt").open(encoding="utf-8", errors="replace") as f:
    for i,line in enumerate(f,1):
        if pat.search(line):
            hits.append((i,line.rstrip()))
print("console_hits", len(hits))
with (out/"console-hits.txt").open("w", encoding="utf-8") as f:
    for i,line in hits:
        f.write(f"{i}|{line[:500]}\n")
# print compact
for i,line in hits[:80]:
    print(f"{i}|{line[:200]}")
if len(hits)>80:
    print("... more", len(hits)-80)
    for i,line in hits[-20:]:
        print(f"{i}|{line[:200]}")
