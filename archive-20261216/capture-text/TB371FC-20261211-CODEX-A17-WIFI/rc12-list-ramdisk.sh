#!/usr/bin/env bash
set -euo pipefail
w=/var/tmp/tb371fc-rc12-power.zQUa4W
gzip -dc "$w/ramdisk" | cpio -it --quiet > "$w/ramdisk-files.txt"
grep -Ei '(^init$|\.dtb$|fdt|kexec|stage[12]|firststage|pm8150|charger)' "$w/ramdisk-files.txt" | head -n 100