#!/usr/bin/env bash
set -euo pipefail
d=/mnt/d/capture/TB371FC-20261211-CODEX-A17-WIFI
w=/var/tmp/tb371fc-rc12-power.zQUa4W
python3 - "$d/live-pmic2" <<'PY'
from pathlib import Path
import sys
root=Path(sys.argv[1])
for p in sorted(root.rglob("*")):
    if p.is_file():
        blob=p.read_bytes()
        if p.name in ("name","compatible","data-role","power-role","interrupt-names"):
            print(p.relative_to(root), blob.replace(b"\0",b" ").decode())
        else:
            print(p.relative_to(root), " ".join(f"{int.from_bytes(blob[i:i+4], 'big'):08x}" for i in range(0,len(blob),4)))
PY
grep -nE 'ADC5_USB_IN_[IV]|CHG_TEMP' /var/tmp/tb371fc-sync-1207-build/src/include/dt-bindings/iio/qcom,spmi-vadc.h
grep -nE 'vreg_l2a_1p2|vreg_l5a|usb_role|usb_1_dwc3|spmi_bus =' "$w/board.dts" | head -n 25