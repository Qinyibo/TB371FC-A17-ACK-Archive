#!/usr/bin/env bash
set -euo pipefail
p=/mnt/aosp17/aosp17-qpr2-work
printf 'AOSP source projects\n'
for repo in external/v4l2_codec2 frameworks/av hardware/interfaces; do
    git -C "$p/$repo" rev-parse --show-toplevel HEAD
done
find /var/tmp -maxdepth 4 -type f \( -iname '*v4l2*service*' -o -iname '*componentstore*' -o -iname '*venus*aidl*' \) -print