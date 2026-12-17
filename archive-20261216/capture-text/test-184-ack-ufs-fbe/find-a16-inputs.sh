#!/bin/bash
set -eu
for root in /var/tmp /home /opt; do
    find "$root" -maxdepth 3 \( -type d -name .repo -o -type d -name target -o -name init_first_stage -o -name init_boot.img -o -iname '*aosp*' \) -print 2>/dev/null
done
