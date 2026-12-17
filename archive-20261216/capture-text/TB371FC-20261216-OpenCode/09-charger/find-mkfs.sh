#!/bin/bash
for p in /mnt/aosp17/tb371fc-p0-clock-1215/align01/clean/out/host/linux-x86/bin/mkfs.erofs \
         /mnt/aosp17/tb371fc-p0-clock-1215/align01/clean/out/host/linux-x86/bin/fsck.erofs \
         /mnt/aosp17/aosp17-qpr2-work/out/host/linux-x86/bin/mkfs.erofs; do
  ls -l "$p" 2>/dev/null || true
done
find /mnt/aosp17 -maxdepth 8 -type f -name mkfs.erofs -not -path '*/system/bin/*' 2>/dev/null | head -40
