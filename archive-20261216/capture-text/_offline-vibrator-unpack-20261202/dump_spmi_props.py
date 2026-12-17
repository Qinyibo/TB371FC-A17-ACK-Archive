import struct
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
        if nodes:
            nodes[-1]["props"][cstr(strings, nameoff)] = raw
    elif tag == FDT_NOP:
        continue
    elif tag == FDT_END:
        break
    else:
        break

def dec(raw):
    if not raw:
        return "(empty)"
    if raw.endswith(b"\x00") and all(32 <= b <= 126 or b == 0 for b in raw):
        return "/".join(s.decode() for s in raw.split(b"\x00") if s)
    if len(raw) % 4 == 0:
        vals = struct.unpack(">" + "I" * (len(raw) // 4), raw)
        return " ".join(hex(v) for v in vals)
    return raw.hex()

for n in nodes:
    if n["path"] in ("/soc@0/spmi@c440000", "/soc@0/spmi@c440000/pmic@0", "/soc@0/spmi@c440000/pmic@0/pon@800"):
        print("NODE", n["path"])
        for k, v in n["props"].items():
            print(f"  {k} = {dec(v)}")
