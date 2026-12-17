#!/bin/bash
set -euo pipefail
for path in /var/tmp /root /home; do
    find "$path" -xdev -type f \
        \( -size 9932111872c -o -size 2013265920c \
           -o -name 'baked-kernelsu.json' -o -iname '*v1.9.2*' -o -iname '*v192*' \) -printf '%s %p\n' 2>/dev/null || true
done
