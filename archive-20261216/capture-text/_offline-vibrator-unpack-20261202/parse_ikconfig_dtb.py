import gzip, re, struct, sys
from pathlib import Path

out = Path(r"D:\capture\_offline-vibrator-unpack-20261202")
image = (out / "payload/Image").read_bytes()
dtb = (out / "payload/board.dtb").read_bytes()

st = image.find(b"IKCFG_ST")
ed = image.find(b"IKCFG_ED", st + 8) if st >= 0 else -1
print(f"IKCFG_ST={st} IKCFG_ED={ed}")
if st < 0:
    sys.exit("no IKCONFIG")
gz = image[st + 8:ed]
gzi = gz.find(b"\x1f\x8b")
cfg = gzip.decompress(gz[gzi:])
(out / "ikconfig-test156").write_bytes(cfg)
text = cfg.decode("utf-8", "replace")
print("IKCONFIG header:", text.splitlines()[0] if text else "?")
for line in text.splitlines():
    if re.search(r"HAPTIC|VIBRATOR|FF_MEMLESS|INPUT_QTI|INPUT_PM8XXX|QPNP_HAP|INPUT_QCOM", line):
        if line.startswith("CONFIG_") or line.startswith("# CONFIG_"):
            print("CFG", line)
for line in text.splitlines():
    if line.startswith("CONFIG_LOCALVERSION") or line.startswith("CONFIG_IKCONFIG"):
        print("META", line)

magic, totalsize, off_dt_struct, off_dt_strings, off_mem_rsvmap, version, last_comp, boot_cpuid, size_dt_strings, size_dt_struct = struct.unpack_from(">10I", dtb, 0)
print(f"FDT magic={magic:#x} totalsize={totalsize} version={version}")
assert magic == 0xd00dfeed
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
        print("unknown tag", tag, "at", pos)
        break

def dec_prop(raw):
    if not raw:
        return ""
    if raw.endswith(b"\x00") and all(32 <= b <= 126 or b == 0 for b in raw):
        return "/".join(s.decode() for s in raw.split(b"\x00") if s)
    if len(raw) % 4 == 0 and len(raw) <= 128:
        vals = struct.unpack(">" + "I" * (len(raw) // 4), raw)
        return " ".join(hex(v) for v in vals)
    return raw[:32].hex() + ("..." if len(raw) > 32 else "")

sel = []
for n in nodes:
    blob = (n["path"] + " " + " ".join(n["props"].keys())).encode() + b"".join(n["props"].values())
    if re.search(br"haptic|vibra|vdd_hap|qti-hap", blob, re.I):
        sel.append(n)
print(f"total nodes={len(nodes)} haptic-related={len(sel)}")
dump = []
for n in sel:
    dump.append(n["path"] or "/")
    for k, v in n["props"].items():
        dump.append(f"  {k} = {dec_prop(v)}")
    dump.append("")
(out / "board-dtb-haptics.txt").write_text("\n".join(dump), encoding="utf-8")
print("\n".join(dump))
if nodes:
    root = nodes[0]
    print("ROOT", {k: dec_prop(v) for k, v in root["props"].items() if k in ("model", "compatible")})
