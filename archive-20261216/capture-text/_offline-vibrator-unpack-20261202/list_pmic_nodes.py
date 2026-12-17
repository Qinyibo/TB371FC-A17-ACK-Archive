import re, struct
from pathlib import Path
dtb = Path(r"D:\capture\_offline-vibrator-unpack-20261202\payload\board.dtb").read_bytes()
magic, totalsize, off_dt_struct, off_dt_strings, off_mem_rsvmap, version, last_comp, boot_cpuid, size_dt_strings, size_dt_struct = struct.unpack_from(">10I", dtb, 0)
FDT_BEGIN_NODE, FDT_END_NODE, FDT_PROP, FDT_NOP, FDT_END = 0x1, 0x2, 0x3, 0x4, 0x9

def cstr(buf, off):
    end = buf.find(b"\x00", off)
    return buf[off:end].decode("utf-8", "replace")

strings = dtb[off_dt_strings:off_dt_strings + size_dt_strings]
pos = off_dt_struct
path = []
nodes = []
while pos + 4 <= off_dt_struct + size_dt_struct:
    tag = struct.unpack_from(">I", dtb, pos)[0]
    pos += 4
    if tag == FDT_BEGIN_NODE:
        end = dtb.find(b"\x00", pos)
        name = dtb[pos:end].decode("utf-8", "replace")
        pos = (end + 4) & ~3
        path.append(name if name else "/")
        nodes.append({"path": "/" + "/".join(p for p in path if p != ""), "props": {}})
    elif tag == FDT_END_NODE:
        path.pop()
    elif tag == FDT_PROP:
        plen, nameoff = struct.unpack_from(">II", dtb, pos)
        pos += 8
        raw = dtb[pos:pos + plen]
        pos = (pos + plen + 3) & ~3
        pname = cstr(strings, nameoff)
        if nodes:
            nodes[-1]["props"][pname] = raw
    elif tag == FDT_NOP:
        continue
    elif tag == FDT_END:
        break
    else:
        break

def dec_prop(raw):
    if not raw:
        return ""
    if raw.endswith(b"\x00") and all(32 <= b <= 126 or b == 0 for b in raw):
        return "/".join(s.decode() for s in raw.split(b"\x00") if s)
    if len(raw) % 4 == 0 and len(raw) <= 128:
        vals = struct.unpack(">" + "I" * (len(raw) // 4), raw)
        return " ".join(hex(v) for v in vals)
    return raw[:24].hex() + ("..." if len(raw) > 24 else "")

pat = re.compile(r"spmi|pm8150|pm8009|pmic|pinctrl@c000|haptic|vibra|leds@|pwm", re.I)
sel = [n for n in nodes if pat.search(n["path"]) or any(pat.search(k) or (isinstance(v, bytes) and pat.search(v.decode("latin1", "replace"))) for k, v in n["props"].items())]
# too broad maybe; print path + compatible + status + reg only
lines = []
for n in nodes:
    if pat.search(n["path"]):
        compat = dec_prop(n["props"].get("compatible", b""))
        status = dec_prop(n["props"].get("status", b"")) or "okay(default)"
        reg = dec_prop(n["props"].get("reg", b""))
        lines.append(f"{n['path']}  compatible={compat}  status={status}  reg={reg}")
Path(r"D:\capture\_offline-vibrator-unpack-20261202\board-dtb-pmic-nodes.txt").write_text("\n".join(lines), encoding="utf-8")
print("pmic-ish nodes", len(lines))
print("\n".join(lines[:200]))
if len(lines) > 200:
    print(f"... {len(lines)-200} more")
