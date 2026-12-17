#!/bin/bash
find /mnt/aosp17/tb371fc-p0-clock-1215 /mnt/aosp17/aosp17-qpr2-work/out/host /mnt/aosp17/tmp_build /mnt/aosp17/vendor_new -name 'host.sha256' -o -name 'config.sha256' 2>/dev/null | head -30
