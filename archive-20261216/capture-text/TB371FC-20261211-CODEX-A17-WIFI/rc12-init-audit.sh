#!/usr/bin/env bash
set -euo pipefail
w=/var/tmp/tb371fc-rc12-power.zQUa4W
gzip -dc "$w/ramdisk" | cpio -i --quiet --to-stdout init > "$w/init.inspect"
file "$w/init.inspect"
grep -nE 'pm8150|fdt|typec|modules/pm8150b|modprobe|insmod' "$w/init.inspect" | tail -n 50