#!/bin/bash
set -euo pipefail
diff -u --label a/pps/tb371fc_smb1396_pps.c --label b/pps/tb371fc_smb1396_pps.c \
  /mnt/d/capture/TB371FC-20261215-P0/PPS-Feedback01/new.c \
  /mnt/d/capture/TB371FC-20261216-OpenCode/10-charge/tb371fc_smb1396_pps.c.v2 \
  > /mnt/d/capture/TB371FC-20261216-OpenCode/10-charge/pps-skip-hw-when-disabled-v2.patch || test $? -eq 1
wc -l /mnt/d/capture/TB371FC-20261216-OpenCode/10-charge/pps-skip-hw-when-disabled-v2.patch
head -3 /mnt/d/capture/TB371FC-20261216-OpenCode/10-charge/pps-skip-hw-when-disabled-v2.patch
