#!/bin/bash
FSCK=/mnt/aosp17/aosp17-qpr2-work/out/host/linux-x86/bin/fsck.erofs
"$FSCK" --help 2>&1 | head -60
echo ===TEST_EXT
"$FSCK" /mnt/aosp17/tb371fc-p0-clock-1215/night-1216-0237/test-ext-orig.img 2>&1 | tail -15
echo ===PNO
"$FSCK" /mnt/aosp17/tb371fc-p0-clock-1215/night-1216-0237/pno/pno02/vendor-pno01.img 2>&1 | tail -15
echo ===CHG
"$FSCK" /mnt/aosp17/tb371fc-p0-clock-1215/charger-assets-01/vendor-chg01.img 2>&1 | tail -15
