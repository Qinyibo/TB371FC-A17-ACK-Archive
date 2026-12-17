#!/bin/bash
set -euo pipefail
diff -u --label a/drivers/gpu/drm/msm/dp/dp_ctrl.c --label b/drivers/gpu/drm/msm/dp/dp_ctrl.c \
  /mnt/aosp17/tb371fc-p0-clock-1215/align01/clean/src/drivers/gpu/drm/msm/dp/dp_ctrl.c \
  /mnt/d/capture/TB371FC-20261216-OpenCode/36-hdmi/dp_ctrl.c.v2 \
  > /mnt/d/capture/TB371FC-20261216-OpenCode/36-hdmi/dp-ctrl-retrain-rollback-v2.patch || test $? -eq 1
wc -l /mnt/d/capture/TB371FC-20261216-OpenCode/36-hdmi/dp-ctrl-retrain-rollback-v2.patch
head -3 /mnt/d/capture/TB371FC-20261216-OpenCode/36-hdmi/dp-ctrl-retrain-rollback-v2.patch
