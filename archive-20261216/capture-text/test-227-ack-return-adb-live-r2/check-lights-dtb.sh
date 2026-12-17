#!/bin/bash
set -euo pipefail
w=/var/tmp/tb371fc-pstore-227.VHGNYP
b="$w/after/dtb"
if [[ ! -f "$b" ]]; then
    w=$(mktemp -d /var/tmp/tb371fc-227-dtb.XXXXXX)
    python3 -B /var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg/unpack_bootimg.py --boot_img /mnt/d/capture/test-227-ack-return-adb/test-227.img --out "$w" >/dev/null
    b="$w/dtb"
fi
dtc -q -I dtb -O dts "$b" | grep -n -B 15 -A 15 -E 'kinetic,ktz8866|ktz8866|backlight@11'
printf 'i2c5='
fdtget -ts "$b" /aliases i2c5
printf 'biassupply='
fdtget -p "$b" /aliases | grep -E 'i2c' | wc -l
