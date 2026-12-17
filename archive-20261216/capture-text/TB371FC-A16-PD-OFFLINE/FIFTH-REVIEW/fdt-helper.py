#!/usr/bin/env python3
"""Build an offline UFS-only 5 V PD qualification candidate; never uses adb/fastboot."""
import hashlib
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

BOOT = "594451a64eea6dfcdd81d6eceebb55ff752dd98243460ea4f789ba1a6b5eaa04"
BOARD = "bbc2bc8c09bb4e754551fc72edfc4212be2b566f028ff8c980ba2182184d85b8"
DTBO = "880b3222322365e0c339fc17257bce36238bc5a98521bc85f422fac94b454fd7"
SPMI = "/soc@0/spmi@c440000"
RAIL = "/soc@0/rsc@18200000/regulators-0/ldo2"
PDO = (100 << 10) | 50  # 5 V / 500 mA, no role/data swap or source caps
PORT = SPMI + "/pmic@2/typec@1500"
CONNECTOR = PORT + "/connector"
IRQ_NAMES = ("or-rid-detect-change","vpd-detect","cc-state-change","vconn-oc",
             "vbus-change","attach-detach","legacy-cable-detect","try-snk-src-detect",
             "sig-tx","sig-rx","msg-tx","msg-rx","msg-tx-failed",
             "msg-tx-discarded","msg-rx-discarded","fr-swap")

def need(test, why):
    if not test:
        raise SystemExit(why)

def sha(blob):
    return hashlib.sha256(blob).hexdigest()

def cmd(*args):
    return subprocess.check_output(args, text=True).strip()

def prop(f, node, name, kind="s"):
    return cmd("fdtget", "-t", kind, str(f), node, name)

def props(f, node):
    return cmd("fdtget", "-p", str(f), node).splitlines()

def parse_fdt(data):
    # Compare every flattened property byte-for-byte, except explicit additions.
    need(len(data) >= 40 and data[:4] == bytes.fromhex("d00dfeed"), "not an FDT")
    _, size, off, strings, _, _, _, _, ss, ds = struct.unpack_from(">10I", data)
    need(size <= len(data) and off + ds <= size and strings + ss <= size, "bad FDT bounds")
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
            need(pos + n <= end and key < ss, "bad FDT property")
            name = data[strings + key:data.index(0, strings + key, strings + ss)].decode()
            nodes["/".join(path) or "/"][name] = data[pos:pos+n]
            pos = (pos + n + 3) & ~3
        elif token == 9:
            need(not path, "bad FDT depth")
            return nodes
        else:
            need(token == 4, "unknown FDT token")
    raise SystemExit("missing FDT end")

def make_dtso():
    edges = [1,3,1,3,1,1,3,1] + [1] * 8
    ints = ", ".join(f"<2 {0x15 if i < 8 else 0x17:#x} {i % 8} {edge}>" for i, edge in enumerate(edges))
    names = ", ".join(f'"{n}"' for n in IRQ_NAMES)
    return f"""/dts-v1/;
/plugin/;
/ {{
 fragment@0 {{
  target-path = "{SPMI}";
  spmi_irq: __overlay__ {{
   #address-cells = <2>;
   #size-cells = <0>;
   #interrupt-cells = <4>;
   pmic@2 {{
    compatible = "qcom,pm8150b", "qcom,spmi-pmic";
    reg = <2 0>;
    interrupt-parent = <&spmi_irq>;
    #address-cells = <1>;
    #size-cells = <0>;
    vbus: usb-vbus-regulator@1100 {{
     compatible = "qcom,pm8150b-vbus-reg";
     reg = <0x1100>;
    }};
    typec@1500 {{
     compatible = "qcom,pm8150b-typec";
     reg = <0x1500>, <0x1700>;
     interrupts = {ints};
     interrupt-names = {names};
     vdd-vbus-supply = <&vbus>;
     vdd-pdphy-supply = <&tb371fc_pdphy_vdd>;
     connector {{
      compatible = "usb-c-connector";
      power-role = "sink";
      data-role = "device";
      op-sink-microwatt = <2500000>;
      sink-pdos = <{PDO:#x}>;
     }};
    }};
   }};
  }};
 }};
}};
"""

def ensure_delta(before, after):
    new = set(after) - set(before)
    added = {SPMI + "/pmic@2", SPMI + "/pmic@2/usb-vbus-regulator@1100", PORT, CONNECTOR}
    need(new == added and set(before) <= set(after), "wrong device-tree node delta")
    for k in before:
        a, b = before[k].copy(), after[k].copy()
        if k == "/__symbols__":
            for temporary in ("tb371fc_pdphy_vdd", "spmi_irq", "vbus"):
                if temporary not in a:
                    b.pop(temporary, None)
        if k == SPMI and "phandle" not in a:
            need("phandle" in b, "missing parent phandle")
            b.pop("phandle")
        need(a == b, f"unexpected change to existing node {k}")
    c = after[CONNECTOR]
    need(c.get("sink-pdos") == struct.pack(">I",PDO), "invalid sink PDO")
    need(c.get("power-role") == b"sink\0" and c.get("data-role") == b"device\0",
         "wrong USB roles")
    need("pd-disable" not in c and "source-pdos" not in c, "wrong PD policy")
    need(after[PORT].get("vdd-pdphy-supply") == before[RAIL].get("phandle"),
         "PD PHY supply did not resolve to the proven 3.072V rail")
    need(after[SPMI + "/pmic@2"]["interrupt-parent"] == after[SPMI]["phandle"],
         "wrong SPMI IRQ parent")

def repack(boot, old, new):
    u = lambda off: struct.unpack_from("<I", boot, off)[0]
    need(boot[:8] == b"ANDROID!" and u(36) == 4096 and u(40) == 2, "wrong boot envelope")
    need(u(24) == 0 and u(1632) == 0, "second stage/recovery DTBO not supported")
    align = lambda n: (n + 4095) & ~4095
    k = boot[4096:4096+u(8)]
    r0 = 4096 + align(len(k))
    r = boot[r0:r0+u(16)]
    d0 = r0 + align(len(r))
    need(boot[d0:d0+u(1648)] == old and not any(boot[d0+len(old):]), "wrong original DTB")
    def bid(d):
        h = hashlib.sha1()
        for part in (k, r, b"", b"", d):
            h.update(part)
            h.update(struct.pack("<I",len(part)))
        return h.digest()
    need(boot[576:596] == bid(old), "boot ID verification failed")
    head = bytearray(boot[:4096])
    struct.pack_into("<I",head,1648,len(new))
    head[576:596] = bid(new)
    rebuilt = bytes(head) + boot[4096:d0] + new
    need(align(len(rebuilt)) <= len(boot), "exceeds original boot size")
    return rebuilt.ljust(len(boot), b"\0")

def main():
    need(len(sys.argv) == 4 and sys.argv[1] == "--offline-reference-only", "blocked from deployment; use --offline-reference-only only for static reproduction")
    src, dest = map(Path, sys.argv[2:])
    boot = (src/"boot_a-unified-full.img").read_bytes()
    old = (src/"unified-board-full.dtb").read_bytes()
    dtbo = src/"ordinary-boot.dtbo"
    need(sha(boot)==BOOT and sha(old)==BOARD and sha(dtbo.read_bytes())==DTBO, "baseline hash mismatch")
    need(not dest.exists(), "output already exists")
    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        f, overlay, merged = (t/n for n in ("base.dtb","candidate.dtbo","merged.dtb"))
        f.write_bytes(old)
        need("lenovo,tb371fc" in prop(f,"/","compatible").split(), "not TB371FC")
        need(prop(f,RAIL,"regulator-name") == "vreg_l2a", "unexpected PD supply name")
        need(prop(f,RAIL,"regulator-min-microvolt","u") ==
             prop(f,RAIL,"regulator-max-microvolt","u") == "3072000", "not stock 3.072V rail")
        need(SPMI + "/pmic@2" not in parse_fdt(old), "SID 2 already declared")
        (t/"pd5.dtso").write_text(make_dtso())
        cmd("fdtput","-t","s",str(f),"/__symbols__","tb371fc_pdphy_vdd",RAIL)
        cmd("dtc","-q","-@","-I","dts","-O","dtb","-o",str(overlay),str(t/"pd5.dtso"))
        cmd("fdtoverlay","-i",str(f),"-o",str(merged),str(overlay))
        new = merged.read_bytes()
        ensure_delta(parse_fdt(old), parse_fdt(new))
        # Existing ordinary boot overlay must still apply unchanged and keep the PD limit.
        cmd("fdtoverlay","-i",str(merged),"-o",str(t/"effective.dtb"),str(dtbo))
        need(prop(t/"effective.dtb", CONNECTOR, "sink-pdos","x") == f"{PDO:x}", "overlay changed candidate limit")
        packed = repack(boot, old, new)
        files = {"boot-unified-pd5-DO-NOT-BOOT.img":packed, "board-unified-pd5.dtb":new,
                 "pd5.dtso":make_dtso().encode(), "pd5.dtbo":overlay.read_bytes()}
        dest.mkdir()
        for name, data in files.items():
            (dest/name).write_bytes(data)
            need(sha((dest/name).read_bytes()) == sha(data), f"writeback {name}")
        manifest = "".join(f"{sha(data)}  {name}\n" for name,data in files.items())
        (dest/"SHA256SUMS").write_text(manifest)
        print(manifest, end="")

if __name__ == "__main__":
    main()
