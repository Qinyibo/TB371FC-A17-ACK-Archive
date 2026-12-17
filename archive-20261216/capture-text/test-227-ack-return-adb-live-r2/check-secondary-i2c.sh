#!/bin/bash
set -euo pipefail
b=/var/tmp/tb371fc-pstore-227.VHGNYP/after/dtb
p=$(fdtget -tx "$b" /soc@0/geniqup@9c0000/i2c@994000/backlight@11 lenovo,secondary-bus)
dtc -q -I dtb -O dts "$b" | grep -B 17 -m 1 "phandle = <0x$p>"
for panel in /soc@0/display-subsystem@ae00000/dsi@ae94000/panel@0 /soc@0/display-subsystem@ae00000/dsi@ae96000/panel@0; do
    if fdtget -p "$b" "$panel" >/dev/null 2>&1; then
        fdtget -ts "$b" "$panel" compatible
        fdtget -tx "$b" "$panel" backlight || true
    fi
done
