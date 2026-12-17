#!/usr/bin/env python3
"""Offline cross-log view of two kernel logs from the same boot.

Outputs only kernel-time milliseconds and event category, never raw message
text or device identifiers. Kernel-time order alone cannot prove causation,
so events are listed independently and are never paired by near timestamps.
"""
import re
import sys

LINE = re.compile(r"^\[\s*(\d+)\.(\d+)\]\s+(.*)$")
CATEGORIES = (
    ("PHY_TIMEOUT", ("phy initialization timed-out",)),
    ("PIPE_DISABLED", ("pipe_clk already disabled",)),
    ("PIPE_UNPREPARED", ("pipe_clk already unprepared",)),
    ("EP0OUT_FAIL", ("failed to enable ep0out",)),
)


def classify(message):
    for name, needles in CATEGORIES:
        if any(needle in message for needle in needles):
            return name
    return None


def parse_line(line):
    match = LINE.match(line.rstrip("\n"))
    if not match:
        return None
    sec, frac, msg = match.groups()
    us = int(frac.ljust(6, "0")[:6])
    cat = classify(msg)
    if cat is None:
        return None
    return (int(sec) * 1000 + us // 1000, us, cat)


def collect(lines):
    seen = {}
    for line in lines:
        item = parse_line(line)
        if item is not None:
            seen.setdefault(item, item)
    return sorted(seen.values(), key=lambda x: (x[0], x[1], x[2]))


def read_lines(paths):
    lines = []
    for path in paths:
        with open(path, encoding="utf-8", errors="replace") as handle:
            lines.extend(handle.readlines())
    return lines


def summarize(events):
    counts = {name: 0 for name, _ in CATEGORIES}
    first_timeout = None
    for ts_ms, _us, cat in events:
        counts[cat] += 1
        if cat == "PHY_TIMEOUT" and first_timeout is None:
            first_timeout = ts_ms
    return counts, first_timeout


def format_report(events):
    counts, first = summarize(events)
    out = ["%d ms  %s" % (ts_ms, cat) for ts_ms, _us, cat in events]
    out.append("")
    out.append("counts: PHY_TIMEOUT=%d PIPE_DISABLED=%d PIPE_UNPREPARED=%d "
               "EP0OUT_FAIL=%d" % (counts["PHY_TIMEOUT"], counts["PIPE_DISABLED"],
                                   counts["PIPE_UNPREPARED"], counts["EP0OUT_FAIL"]))
    out.append("first PHY timeout: %s" % (
        "%d ms" % first if first is not None else "none"))
    out.append("note: kernel-time order only; it cannot prove causation or pairing.")
    return "\n".join(out)


def main(argv):
    if len(argv) != 3:
        print("usage: python3 events.py LOG_A LOG_B", file=sys.stderr)
        return 2
    print(format_report(collect(read_lines(argv[1:]))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
