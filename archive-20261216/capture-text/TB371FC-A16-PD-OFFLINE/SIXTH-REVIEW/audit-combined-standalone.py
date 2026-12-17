#!/usr/bin/env python3
"""Read-only TB371FC release gate. Nothing in this audit authorizes flashing."""
import hashlib
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

BASE = "bbc2bc8c09bb4e754551fc72edfc4212be2b566f028ff8c980ba2182184d85b8"
BOOT = "594451a64eea6dfcdd81d6eceebb55ff752dd98243460ea4f789ba1a6b5eaa04"
BLOCKED_BOOT = "51fc37808c961c4ef85c656f0b856241461849cf6c5f92b8a29ffa7f45cd7ebe"
DTBO = "c1000d95b0177df0f52b93a941352b42a6aaf6c8c64c2b4653778ac26cedd372"
PD = "77822f680e438467e29ced0417c470c6c2dd6824043fe223dd0d2c347816a687"
TORCH = "0ffc230f0d1ccffef824d0061dedfa895ea629527fa211144827a6536804901c"
BUS = "/soc@0/spmi@c440000"
P = BUS + "/pmic@2/typec@1500"
LED = BUS + "/pmic@5/led-controller@d300/led-0"
RAIL = "/soc@0/rsc@18200000/regulators-0/ldo2"
GUARD = "lenovo,fixed-5v-test-only"

def assert_ok(condition, msg):
    if not condition:
        raise SystemExit(msg)

def h(data):
    return hashlib.sha256(data).hexdigest()

def status(digest):
    if digest == BOOT:
        return "BASELINE_REFERENCE_ONLY"
    if digest == BLOCKED_BOOT:
        return "BLOCKED_WITHDRAWN_PD5"
    return "BLOCKED_UNVERIFIED_OR_MIXED"

def do(*a):
    subprocess.run(tuple(map(str,a)),check=True)

def parse_fdt(data):
    # Compare every flattened property byte-for-byte, except explicit additions.
    assert_ok(len(data) >= 40 and data[:4] == bytes.fromhex("d00dfeed"), "not an FDT")
    _, size, off, strings, _, _, _, _, ss, ds = struct.unpack_from(">10I", data)
    assert_ok(size <= len(data) and off + ds <= size and strings + ss <= size, "bad FDT bounds")
    pos, end = off, off + ds
    path, nodes = [], {}
    while pos + 4 <= end:
        token, = struct.unpack_from(">I", data, pos)
        pos += 4
        if token == 1:
            z = data.index(0, pos, end)
            path.append(data[pos:z].decode())
            nodes["/".join(path) or "/"] = {}
            pos = (z + 4) & ~3
        elif token == 2:
            path.pop()
        elif token == 3:
            n, key = struct.unpack_from(">2I", data, pos)
            pos += 8
            assert_ok(pos + n <= end and key < ss, "bad FDT property")
            name = data[strings + key:data.index(0, strings + key, strings + ss)].decode()
            nodes["/".join(path) or "/"][name] = data[pos:pos+n]
            pos = (pos + n + 3) & ~3
        elif token == 9:
            assert_ok(not path, "bad FDT depth")
            return nodes
        else:
            assert_ok(token == 4, "unknown FDT token")
    raise SystemExit("missing FDT end")

def check_props(nodes):
    n = nodes[P+"/connector"]
    assert_ok(n["sink-pdos"] == struct.pack(">I",0x19032) and "source-pdos" not in n,
              "candidate PDO not the archived fixed-only table")
    refl = nodes[BUS]["phandle"]
    assert_ok(nodes[BUS+"/pmic@2"]["interrupt-parent"] == refl, "wrong PD IRQ parent")
    assert_ok(nodes[P]["vdd-pdphy-supply"] == nodes[RAIL]["phandle"], "wrong PD PHY supply")
    assert_ok(nodes[P]["vdd-vbus-supply"] == nodes[BUS+"/pmic@2/usb-vbus-regulator@1100"]["phandle"],
              "wrong Type-C VBUS regulator")
    led = nodes[LED]
    assert_ok(led["led-sources"] == struct.pack(">I",1) and
              led["led-max-microamp"] == struct.pack(">I",50000) and
              led["default-state"] == b"off\0" and "flash-max-microamp" not in led,
              "wrong torch channel/cap/strobe state")
    return n

if __name__ == "__main__":
    args = list(map(Path,sys.argv[1:]))
    assert_ok(len(args)==5,"usage: audit.py BASE.dtb DTBO_A.img PD.dtbo TORCH.dtbo BOOT_TO_CLASSIFY.img")
    base, dtbo, pd, torch, boot = args
    print(status(h(boot.read_bytes())), flush=True)
    assert_ok(all(h(f.read_bytes())==e for f,e in zip(args[:4],(BASE,DTBO,PD,TORCH))),"unrecognized audit inputs")
    parse=parse_fdt
    n0=parse(base.read_bytes())
    with tempfile.TemporaryDirectory() as temp:
        w=Path(temp)
        copy=w/"base.dtb"; copy.write_bytes(base.read_bytes())
        do("fdtput","-t","s",copy,"/__symbols__","tb371fc_pdphy_vdd",RAIL)
        db=dtbo.read_bytes()
        magic,total,hlen,elen,num,off,page,ver=struct.unpack_from(">8I",db)
        assert_ok(magic==0xd7b7ab1e and num==14 and elen==32 and total<=len(db),"wrong DTBO table")
        size,offset=struct.unpack_from(">2I",db,off+2*elen)
        assert_ok(offset+size<=total,"malformed entry 2")
        entry=w/"actual-entry2.dtbo"; entry.write_bytes(db[offset:offset+size])
        merged=[]
        for i, files in enumerate(((pd,torch),(torch,pd))):
            flat=w/f"mix-{i}.dtb"
            do("fdtoverlay","-i",copy,"-o",flat,*files)
            nodes=parse(flat.read_bytes())
            leaves={BUS+"/pmic@2",BUS+"/pmic@2/usb-vbus-regulator@1100",P,P+"/connector",
                    BUS+"/pmic@4",BUS+"/pmic@5",LED.rsplit("/",1)[0],LED}
            assert_ok(set(nodes)-set(n0)==leaves and set(n0)<=set(nodes),"unexpected node delta")
            for path in n0:
                if path in ("/__symbols__",BUS):
                    continue
                assert_ok(n0[path]==nodes[path],"preexisting node changed: "+path)
            assert_ok(GUARD not in check_props(nodes),"archives changed")
            withstock=w/f"mix-stock-{i}.dtb"
            do("fdtoverlay","-i",flat,"-o",withstock,entry)
            actual=parse(withstock.read_bytes()); check_props(actual)
            merged.append(nodes)
        assert_ok(merged[0]==merged[1],"overlay-order mismatch")
        print("Both merge orders equivalent; pin/supply/IRQ and torch checks OK before and after actual DTBO index 2")
        print("BLOCKED: archived PD connector lacks "+GUARD)
        print("BLOCKED: no hardware ICL/sink-off proof; no torch sync/timeout proof")
        # No ready state is possible for these archived sources.
        raise SystemExit(3)
