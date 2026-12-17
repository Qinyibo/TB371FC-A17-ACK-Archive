#!/usr/bin/env python3
"""Per-run timeline for the test-081 captures (byte-correct, reconfig-aware).

Fixes over D:\\capture\\timeline.py
---------------------------------
1. Byte offsets, not character offsets.  console-chunks.jsonl carries a byte
   count per write, so a chunk's start offset is a *byte* offset.  The old code
   sliced a decoded str with those offsets (text[a:b]) -- correct only while
   every byte is ASCII.  This version slices the raw bytes and decodes after.
2. The 0104 -> 0106 gadget re-enumeration is a *normal* reconfiguration
   (CDC console -> ADB enabled), not a reset.  The old code took the first
   "usb_absent with previous android_usb", which is that reconfiguration
   whenever the 0.2 s sampler happens to catch the gap between the two PIDs.
   This version classifies a disappearance as a reset only when the device does
   NOT come back as android_usb: the next presence must be r108_stage1 /
   fastboot, or nothing at all.
3. Reports the seven moments separately, including "console last output",
   which is a property of the console gadget, not of the device dying.

Usage:  python timeline_fixed.py <run-dir> [label]
"""
import json, re, sys, os, bisect
from datetime import datetime, timezone

CHUNK = 'console-chunks.jsonl'
TEXT = 'console-cdc.txt'
EVENTS = 'events.jsonl'
USB = 'usb-timeline.jsonl'

RECONFIG_GRACE_S = 60.0   # a disappearance followed by android_usb inside this is a reconfig


def parse(ts):
    t = datetime.fromisoformat(ts.replace('Z', '+00:00'))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def loc(t):
    return t.astimezone().strftime('%H:%M:%S.%f')[:-3] if t else '-'


def iso(t):
    return t.astimezone().isoformat(timespec='milliseconds') if t else '-'


def load_jsonl(path):
    out = []
    with open(path, encoding='utf-8', errors='replace') as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def usb_pid(interfaces):
    """Return the USB PID (hex string) seen in the interface ids, e.g. '0104'."""
    for i in interfaces or []:
        m = re.search(r'PID_([0-9A-Fa-f]{4})', i)
        if m:
            return m.group(1).upper()
    return None


def usb_classes(interfaces):
    """Map interface string -> coarse class."""
    out = []
    for i in interfaces or []:
        up = i.upper()
        if 'PID_D00D' in up:
            out.append(('fastboot', i))
        elif 'R108-STAGE1' in up:
            out.append(('r108_stage1', i))
        elif 'LINUX618-DIAG' in up:
            out.append(('android_usb', i))
        else:
            out.append(('other', i))
    return out


def main():
    run = sys.argv[1]
    label = sys.argv[2] if len(sys.argv) > 2 else os.path.basename(run.rstrip('\\/'))

    # ---- console chunks: byte offsets ------------------------------------
    times, offs = [], []
    off = 0
    for o in load_jsonl(os.path.join(run, CHUNK)):
        times.append(parse(o['utc']))
        offs.append(off)
        off += int(o.get('bytes') or 0)
    raw = open(os.path.join(run, TEXT), 'rb').read()

    def chunk_at(b):
        i = bisect.bisect_right(offs, b) - 1
        return i

    def time_at(b):
        i = chunk_at(b)
        return times[i] if i >= 0 else None

    def line_at(b):
        s = raw.rfind(b'\n', 0, b)
        s = 0 if s < 0 else s + 1
        e = raw.find(b'\n', b)
        if e < 0:
            e = len(raw)
        return raw[s:e].decode('utf-8', 'replace')

    # ---- USB state machine ------------------------------------------------
    samples = load_jsonl(os.path.join(run, USB))
    transitions = []          # (utc, present, class, pid, interface)
    prev_key = None
    for s in samples:
        t = parse(s['utc'])
        cl = usb_classes(s.get('matching_interfaces'))
        if cl:
            cls, iface = cl[0]
            key = ('present', cls, usb_pid([iface]))
            if key != prev_key:
                transitions.append((t, True, cls, usb_pid([iface]), iface))
        else:
            key = ('absent',)
            if key != prev_key:
                transitions.append((t, False, None, None, None))
        prev_key = key

    # disappearance -> is it a reset?
    disconnects = []
    for i, tr in enumerate(transitions):
        if tr[1]:
            continue
        nxt = None
        for tr2 in transitions[i + 1:]:
            if tr2[1]:
                nxt = tr2
                break
        disconnects.append((tr[0], nxt))

    def is_reconfig(d):
        t_abs, nxt = d
        if nxt is None:
            return False
        if nxt[2] != 'android_usb':
            return False
        return (nxt[0] - t_abs).total_seconds() <= RECONFIG_GRACE_S

    first_diag = next((tr for tr in transitions if tr[1] and tr[2] == 'android_usb' and tr[3] == '0104'), None)

    # Only disappearances that happen while the Android gadget is up can be the
    # reset of this session.  Everything earlier belongs to the fastboot ->
    # stage1 -> android_usb bring-up.
    if first_diag:
        disconnects = [d for d in disconnects if d[0] > first_diag[0]]
    reconfigs = [d for d in disconnects if is_reconfig(d)]
    resets = [d for d in disconnects if not is_reconfig(d)]
    adb_switch = next((tr for tr in transitions if tr[1] and tr[2] == 'android_usb' and tr[3] == '0106'), None)
    reset = resets[0] if resets else None
    r108 = None
    if reset and reset[1]:
        r108 = reset[1]
    elif reset:
        for tr in transitions:
            if tr[1] and tr[2] == 'r108_stage1' and tr[0] > reset[0]:
                r108 = tr
                break

    # ---- previous USB sample before the 0104 sighting --------------------
    prev_loc = '-'
    if first_diag:
        for s in samples:
            ts = parse(s['utc'])
            if ts >= first_diag[0]:
                break
            prev_loc = loc(ts)

    # ---- console last output of the Android session ----------------------
    # The console gadget is torn down when the USB composition changes to 0106.
    # Take the last chunk delivered before that transition (or before the
    # console_detached event, whichever comes first).
    events = load_jsonl(os.path.join(run, EVENTS))
    cut = adb_switch[0] if adb_switch else None
    for e in events:
        if e.get('event') != 'console_detached':
            continue
        td = parse(e['utc'])
        # only the detach that belongs to the 0104 -> 0106 reconfiguration
        if cut is not None and abs((cut - td).total_seconds()) > 10.0:
            continue
        if cut is None or td < cut:
            cut = td

    last_i = None
    for i, t in enumerate(times):
        if cut is None or t <= cut:
            last_i = i
        else:
            break
    console_last = None
    if last_i is not None:
        a = offs[last_i]
        b = offs[last_i + 1] if last_i + 1 < len(offs) else len(raw)
        seg = raw[a:b].decode('utf-8', 'replace')
        lines = [l for l in seg.splitlines() if l.strip()]
        console_last = (times[last_i], lines[-1] if lines else '', a, b)

    # ---- kernel t0 --------------------------------------------------------
    # The autoconfig marker carries the kernel's own uptime, and its chunk has a
    # host timestamp, so t0 = host_time - uptime (error < one 4 KiB chunk).
    t0 = None
    t0_src = None
    for m in re.finditer(rb'\[\s*(\d+\.\d+)\]\s+TB371FC_AUTOCONFIG: START', raw):
        up = float(m.group(1))
        t0 = time_at(m.start()).timestamp() - up
        t0_src = (up, time_at(m.start()))
        break
    if t0 is not None:
        t0 = datetime.fromtimestamp(t0, tz=timezone.utc)

    # ---- autoconfig steps -------------------------------------------------
    steps = []
    for m in re.finditer(rb'TB371FC_AUTOCONFIG: STEP (\S+) (OK|FAIL)([^\n]*)', raw):
        steps.append((time_at(m.start()), m.group(1).decode(), m.group(2).decode(),
                      m.group(3).decode().strip()))

    # ---- report -----------------------------------------------------------
    print(f"### {label}")
    print(f"run dir                  {run}")
    print(f"console bytes / chunks   {len(raw)} / {len(times)}  (sum={off})")
    print(f"capture_started          {loc(parse(events[0]['utc'])) if events else '-'}")
    print()
    print(f"1. kernel t0 (6.18)      {loc(t0)}   [inferred: host chunk time - kernel uptime]")
    if t0_src:
        print(f"   anchor                uptime={t0_src[0]:.6f}s at host {loc(t0_src[1])}  (error < 1 chunk ~0.4s)")
    print(f"2. PID 0104 enumerated   {loc(first_diag[0]) if first_diag else '-'}"
          f"   [0.2s sampler: true moment in ({prev_loc}, {loc(first_diag[0]) if first_diag else '-'}]]")
    if steps:
        ok = [s for s in steps if s[2] == 'OK']
        print(f"3. autoconfig steps OK   {len(ok)} steps, last {loc(ok[-1][0]) if ok else '-'}"
              f"  ({', '.join(s[1] for s in ok)})")
        for s in steps:
            print(f"     {loc(s[0])}  {s[1]:12s} {s[2]} {s[3][:80]}")
    else:
        print("3. autoconfig steps OK   - (no STEP lines)")
    if console_last:
        print(f"4. console last output   {loc(console_last[0])}   bytes {console_last[2]}..{console_last[3]}")
        print(f"     last line           {console_last[1][:150]}")
    print(f"5. PID 0106 enumerated   {loc(adb_switch[0]) if adb_switch else '-'}   (normal gadget reconfig)")
    if reset:
        print(f"6. USB absent (reset)    {loc(reset[0])}")
    else:
        print("6. USB absent (reset)    - none classified as reset")
    print(f"7. R108 re-enumerated    {loc(r108[0]) if r108 else '-'}")
    print()
    if console_last and reset:
        print(f"   console silence -> reset       {(reset[0] - console_last[0]).total_seconds():.1f} s")
    if t0 and reset:
        print(f"   kernel t0 -> reset             {(reset[0] - t0).total_seconds():.1f} s")
    if first_diag and adb_switch:
        print(f"   diag 0104 -> adb 0106          {(adb_switch[0] - first_diag[0]).total_seconds():.1f} s")
    if reset and r108:
        print(f"   USB absent -> R108             {(r108[0] - reset[0]).total_seconds():.1f} s")
    print(f"   reconfigs ignored as resets    {len(reconfigs)}")
    for d in reconfigs:
        print(f"     reconfig at {loc(d[0])} -> back as {d[1][2]}/{d[1][3]} after "
              f"{(d[1][0]-d[0]).total_seconds():.2f} s")
    print()


if __name__ == '__main__':
    main()
