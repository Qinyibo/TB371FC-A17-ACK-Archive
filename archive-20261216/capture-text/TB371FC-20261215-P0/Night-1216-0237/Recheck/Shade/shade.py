#!/usr/bin/env python3
"""离线汇总 ShadeTouchLog 手势；只输出白名单字段，不输出原始日志行。"""
import re
import sys

STAGES = ("StatusBarRoot(cached)", "StatusBarRoot", "SceneWindowRootView", "SceneContainer")
EVENTS = ("DOWN", "MOVE", "UP", "CANCEL")
_RE_VIEW = re.compile(
    r"(?:view=)?([A-Za-z][A-Za-z0-9()_]*)\s*,\s*type=(DOWN|MOVE|UP|CANCEL)\b"
)
_RE_DOWN = re.compile(r"\bdowntime=(-?\d+)\b")
_RE_DISP = re.compile(r"\bdisplayId=(-?\d+)\b")
# 日志行前缀：可选时间戳 + 级别/tag（logcat 风格 I/Tag: 或 threadtime 风格 D tag:）。
_RE_HEADER = re.compile(
    r"^\s*(?:\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\.\d{3}\s+)?"
    r"(?:[VDIWEFA]/([A-Za-z0-9_.]+)|[VDIWEFA]\s+([A-Za-z0-9_.]+)):\s*(.*)$"
)


def _message(line):
    """仅接受带日志前缀的记录或裸 Touch: 行；其余任意文本一律拒绝。"""
    m = _RE_HEADER.match(line)
    if m:
        tag = m.group(1) or m.group(2)
        msg = m.group(3)
        if tag == "ShadeTouchLog" or (tag == "systemui.shade.touch" and msg.startswith("Touch:")):
            return msg
        return None
    stripped = line.lstrip()
    if stripped.startswith("Touch:"):
        return stripped
    return None


def parse_lines(text):
    """返回 {(downtime, displayId|None): {stage: {event, ...}}}。"""
    groups = {}
    for line in text.splitlines():
        msg = _message(line)
        if msg is None:
            continue
        m = _RE_VIEW.search(msg)
        d = _RE_DOWN.search(msg)
        if not m or not d or m.group(1) not in STAGES:
            continue
        disp = _RE_DISP.search(msg)
        key = (int(d.group(1)), int(disp.group(1)) if disp else None)
        groups.setdefault(key, {}).setdefault(m.group(1), set()).add(m.group(2))
    return groups


def _types(events):
    return ",".join(e for e in EVENTS if e in events)


def render(groups):
    out = ["ShadeTouchLog 匿名分组（不推断面板状态）"]
    ordered = sorted(
        groups.items(),
        key=lambda kv: (kv[0][0], kv[0][1] is None, kv[0][1] or 0),
    )
    for (downtime, disp), stages in ordered:
        present = [s for s in STAGES if s in stages]
        last = max(STAGES.index(s) for s in present)
        missing = [s for s in STAGES[:last] if s not in stages]
        all_ev = set().union(*stages.values())
        term = "CANCEL" if "CANCEL" in all_ev else ("UP" if "UP" in all_ev else "未终止")
        out.append("组 downtime=%d displayId=%s" % (downtime, "未记录" if disp is None else disp))
        out.append("  实际层次: " + " -> ".join(present))
        out.append(
            "  阶段事件: " + " | ".join("%s[%s]" % (s, _types(stages[s])) for s in present)
        )
        out.append("  缺失上游: " + (", ".join(missing) if missing else "无"))
        out.append("  终止状态: " + term)
    if len(out) == 1:
        out.append("未找到匹配的 ShadeTouchLog 手势记录")
    return "\n".join(out)


def main(argv):
    if len(argv) != 2:
        print("用法: python3 shade.py 日志文件名", file=sys.stderr)
        return 2
    try:
        with open(argv[1], "r", encoding="utf-8", errors="replace") as f:
            text = f.read()
    except OSError as e:
        print("读取失败: %s" % e.strerror, file=sys.stderr)
        return 1
    print(render(parse_lines(text)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
