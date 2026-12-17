#!/usr/bin/env bash
set -euo pipefail
w=/var/tmp/tb371fc-rc12-pm8150b.iRe75C
d=/mnt/d/capture/TB371FC-20261211-CODEX-A17-WIFI
python3 - "$w/abl-simulated.dtb" "$d/live-pmic2" <<'PY'
from pathlib import Path
from subprocess import check_output
from sys import argv
blob, snap = argv[1], Path(argv[2])
node = "/soc@0/spmi@c440000/pmic@2"
for rel in ("#address-cells", "#size-cells", "reg", "compatible", "typec@1500/reg", "typec@1500/compatible", "typec@1500/interrupts", "typec@1500/interrupt-names", "typec@1500/vdd-pdphy-supply", "typec@1500/connector/data-role", "typec@1500/connector/power-role", "typec@1500/connector/sink-pdos", "typec@1500/connector/op-sink-microwatt", "usb-vbus-regulator@1100/compatible", "usb-vbus-regulator@1100/reg"):
    p = Path(rel)
    data = check_output(["fdtget", "-t", "bx", blob, "/".join((node, *p.parts[:-1])), p.name])
    assert bytes(int(byte,16) for byte in data.split()) == (snap/p).read_bytes(), rel
    print("MATCH", rel)
def prop(where, what):
    return check_output(["fdtget", "-t", "x", blob, node + where, what]).decode().strip()
assert prop("/typec@1500", "vdd-vbus-supply") == prop("/usb-vbus-regulator@1100", "phandle")
assert prop("/charger@1000", "io-channels").split() == [prop("/adc@3100", "phandle"), "8", prop("/adc@3100", "phandle"), "7"]
assert check_output(["fdtget", "-t", "x", blob, node.rsplit("/", 1)[0], "#interrupt-cells"]).strip() == b"4"
print("MATCH local regulator and ADC phandles")
PY