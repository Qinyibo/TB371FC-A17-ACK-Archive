#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
for attempt in $(seq 1 900); do
    if test -s Image-022 && grep -q 'Leaving directory.*linux/source' <(tail -2 kernel-build-022.log); then
        cp --reflink=auto --sparse=always data-base.raw data-022.raw
        python3 capture-022.py >capture-022.log 2>&1 &
        exec bash run-022.sh >stdout-022.log 2>qemu-022.log
    fi
    sleep 2
done
exit 1
